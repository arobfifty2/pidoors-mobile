"""In-place Debian 13 upgrade. Run only from an authenticated, root-owned release."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import ssl
import subprocess
import tempfile
import time
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parent
WEB = Path('/var/www/pidoors')
UI = Path('/var/www/pidoors-ui')
MOBILE = WEB/'includes/mobile'
API = WEB/'api.php'
FLAG = MOBILE/'enabled'
WEB_CA = None
ORIGIN = 'https://192.168.0.195'
VERSION = '0058.1'
DDL = ROOT/'0058.1.sql'
ANCHOR = b'secure_session_start($config);'
BACKUPS = Path('/root')
LEDGER = 'm58_migrations'


def require(value, message):
    if not value:
        raise RuntimeError(message)


def run(*args, **opts):
    return subprocess.run(args, check=True, **opts)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sql(text):
    return run('mariadb','--protocol=socket','--batch','--skip-column-names','access',
               input=text, text=True, stdout=subprocess.PIPE).stdout.strip()


def ddl():
    source = re.sub(r'(?m)^--.*$', '', DDL.read_text())
    statements = {}
    for stmt in source.split(';'):
        if not stmt.strip():
            continue
        match = re.match(r'CREATE TABLE (m(?:52|58)_[a-z_]+) \(', stmt.strip())
        require(match and match[1] not in statements, 'Unexpected migration statement')
        statements[match[1]] = stmt.strip()
    require(len(statements)==10, 'Unexpected table count')
    return statements


def shape(table, canonical=None):
    # Preserve the schema fingerprint across row inserts.
    result = sql('SHOW CREATE TABLE ' + table)
    if canonical:
        result = result.replace(table,canonical)
    return hashlib.sha256(re.sub(r' AUTO_INCREMENT=\d+', '', result).encode()).hexdigest()


def migrate(write=False):
    statements = ddl()
    tables = set(sql('SHOW TABLES').splitlines())
    known = {}
    pending = set()
    if LEDGER in tables:
        for line in sql('SELECT table_name,revision,source_sha,shape_sha FROM m58_migrations').splitlines():
            table, revision, source, fingerprint = line.split('\t')
            require(table in statements and revision == VERSION and source == digest(DDL)
                    and table not in known, 'Migration or schema drift')
            if fingerprint=='pending':
                pending.add(table)
                continue
            require(table in tables and shape(table)==fingerprint,'Table shape drift')
            known[table] = fingerprint
    require(set(statements).intersection(tables)<=set(known)|pending, 'Untracked table detected. Stop for DDL review.')
    if not write:
        return len(known)
    if LEDGER not in tables:
        sql('CREATE TABLE m58_migrations (table_name VARCHAR(64) PRIMARY KEY, revision VARCHAR(24) NOT NULL, '
            'source_sha CHAR(64) NOT NULL, shape_sha CHAR(64) NOT NULL, applied_at DATETIME NOT NULL) ENGINE=InnoDB')
    for table, stmt in statements.items():
        if table not in known:
            if table not in pending:
                sql(f"INSERT INTO m58_migrations VALUES ('{table}','{VERSION}','{digest(DDL)}','pending',UTC_TIMESTAMP())")
            if table not in tables:
                sql(stmt)
            else:
                # DDL committed before the fingerprint update. Compare the exact
                # MariaDB-rendered shape before resuming an empty journaled table.
                require(sql('SELECT COUNT(*) FROM '+table)=='0','Pending table contains rows')
                reference = 'm58_check_'+os.urandom(10).hex()
                sql(stmt.replace('CREATE TABLE '+table+' (','CREATE TABLE '+reference+' (',1))
                try:
                    require(shape(reference,table)==shape(table),'Pending table shape mismatch')
                finally:
                    sql('DROP TABLE '+reference)
            sql(f"UPDATE m58_migrations SET shape_sha='{shape(table)}',applied_at=UTC_TIMESTAMP() "
                f"WHERE table_name='{table}' AND shape_sha='pending'")
    require(migrate()==len(statements), 'Incomplete migration')


def hook(original):
    addition = (ROOT/'hook.txt').read_bytes()
    require(original.count(ANCHOR)==1 and addition not in original, 'Unexpected router or already installed')
    for part in (b'function require_admin_auth(', b'function require_csrf(', b'database/db_connection.php'):
        require(part in original, 'Incompatible router')
    return original.replace(ANCHOR, addition+ANCHOR)


def web_context(path):
    require(path and path.is_absolute() and path.is_file(), 'Supply an absolute public Web CA file')
    require(not path.resolve().is_relative_to('/etc/mysql'), 'Use the dedicated Web CA')
    pem = path.read_text(encoding='ascii').strip()
    require(re.fullmatch(r'-----BEGIN CERTIFICATE-----[A-Za-z0-9+/=\s]+-----END CERTIFICATE-----', pem),
            'Expected one public Web CA certificate')
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.verify_flags |= ssl.VERIFY_X509_STRICT
    context.hostname_checks_common_name = False
    context.load_verify_locations(cadata=pem)
    require(context.cert_store_stats()['x509_ca']==1, 'Expected a CA certificate')
    return context


def tls_check():
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args):
            return None
    context = web_context(WEB_CA)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect(),
                                         urllib.request.HTTPSHandler(context=context))
    with opener.open(ORIGIN+'/',timeout=8) as r:
        require(r.status==200 and r.headers.get_content_type()=='text/html', 'Unexpected portal')
    return opener


def probe():
    opener = tls_check()
    # A dummy bearer must reach PHP. The admin route rejects mixed authority before session handling.
    request = urllib.request.Request(ORIGIN+'/api/v1/admin/capabilities', headers={'Authorization':'Bearer synthetic-probe'})
    try:
        with opener.open(request,timeout=8):
            raise RuntimeError('Mixed authority accepted')
    except urllib.error.HTTPError as exc:
        require(exc.code==403 and json.loads(exc.read(4096)).get('error')=='session-only',
                'Verify Nginx passes Authorization to PHP-FPM')
    for path in ('me/state','admin/employees'):
        try:
            with opener.open(ORIGIN+'/api/v1/'+path,timeout=8):
                raise RuntimeError('Anonymous access accepted')
        except urllib.error.HTTPError as exc:
            require(exc.code==401 and exc.headers.get_content_type()=='application/json',
                    'Missing anonymous denial for '+path)
            data = json.loads(exc.read(4096))
            require(data.get('error')=='profile' if path=='me/state' else data.get('ok') is False,
                    'Unexpected auth response')


def auth_fingerprints(web):
    result = {}
    for file,names in [('api.php', ('json_error','require_auth','require_admin_auth','require_csrf')),
                       ('includes/security.php', ('secure_session_start','is_logged_in','verify_csrf_token'))]:
        source=(web/file).read_text(encoding='utf-8')
        for name in names:
            match=re.search(r'(?ms)^function\s+'+name+r'\s*\(.*?^}',source)
            require(match, 'Missing authentication helper '+name)
            result[name]=hashlib.sha256(match[0].encode()).hexdigest()
    return result


def check_nginx(config):
    text=re.sub(r'(?m)#.*$', '', config)
    routes=re.findall(r'location\s+~\s+\^/api/\(\.\*\)\$\s*\{([^{}]*)\}',text)
    require(any(all(re.search(pattern,r) for pattern in [
        r'fastcgi_pass\s+unix:[^;]+;',r'fastcgi_param\s+SCRIPT_FILENAME\s+/var/www/pidoors/api\.php;',
        r'fastcgi_param\s+PATH_INFO\s+/\$1;',r'include\s+(?:/etc/nginx/)?fastcgi_params;'])
        and not re.search(r'fastcgi_pass_request_headers\s+off',r) for r in routes),
        'Review the installed Nginx /api/ mapping before proceeding')
    require(re.search(r'root\s+/var/www/pidoors-ui;',text) and
            re.search(r'fastcgi_param\s+HTTPS\s+\$https\b',text) and
            re.search(r'fastcgi_param\s+REQUEST_URI\s+\$request_uri;',text),
            'Review portal root and FastCGI HTTPS / REQUEST_URI configuration')


def compatible():
    require(auth_fingerprints(WEB)==json.loads((ROOT/'auth.json').read_text()),
            'Installed authentication helpers differ from reviewed 0.4.11')
    check_nginx(run('nginx','-T',text=True,stdout=subprocess.PIPE).stdout)
    # stdin lets www-data run this read-only check without granting access to /root.
    reply=run('runuser','-u','www-data','--','php','-d','display_errors=0',
              input=(ROOT/'permissions.php').read_bytes(),cwd=WEB,stdout=subprocess.PIPE)
    require(reply.stdout.strip()==b'COMPATIBLE','Verify application DB connections and schema grants')


def preflight():
    require((WEB/'VERSION').read_text().strip() in ('0.4.11','v0.4.11'), 'Check installed version')
    require(not MOBILE.exists() and not MOBILE.is_symlink(), 'Mobile tree already present')
    require((UI/'index.html').is_file() and (UI/'assets').is_dir(), 'Unexpected UI layout')
    require(not any(p.is_symlink() for p in (API,WEB,UI,UI/'assets',UI/'index.html',WEB/'includes')),
            'Review custom symlinks')
    hook(API.read_bytes())
    require(b'<?php' in API.read_bytes() and b'PIDOORS_MOBILE_ROUTE' not in API.read_bytes(),'Unexpected router')
    compatible()
    run('php-fpm8.4','-t')
    run('systemctl','is-active','php8.4-fpm','mariadb','nginx')
    run('php','-r','exit(extension_loaded("pdo_mysql") ? 0 : 1);')
    for p in (ROOT/'mobile').glob('*.php'):
        run('php','-l',p)
    tls_check()
    require(sql("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema IN ('users','access') "
                "AND table_type='BASE TABLE' AND engine<>'InnoDB'")=='0', 'Review nontransactional backups')
    require(sql("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema='access' "
                "AND table_name IN ('cards','access_groups','access_schedules') AND column_name='id' "
                "AND data_type='int' AND column_type NOT LIKE '%unsigned%' AND column_key='PRI'")=='3',
            'Legacy foreign key mismatch')
    sql('SELECT id,admin,active FROM users.users LIMIT 0; SELECT id,active FROM cards LIMIT 0')
    require(sql("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='users' "
                "AND table_name='users' AND engine='InnoDB'")=='1','Unexpected administrative schema')
    print('Preflight OK. Recorded mobile tables:', migrate())


def backup():
    folder = BACKUPS/time.strftime('pidoors-m58-%Y%m%dT%H%M%SZ',time.gmtime())
    folder.mkdir(mode=0o700)
    print('Backup:',folder,flush=True)
    with (folder/'database.sql').open('xb') as out:
        run('mariadb-dump','--protocol=socket','--single-transaction','--quick','--routines',
            '--events','--triggers','--hex-blob','--databases','access','users',stdout=out)
    require((folder/'database.sql').stat().st_size>0,'Empty dump')
    run('gzip',folder/'database.sql')
    run('gzip','-t',folder/'database.sql.gz')
    paths = [WEB,UI,Path('/etc/nginx'),Path('/etc/php'),Path('/etc/mysql'),
             Path('/etc/ssl/certs/pidoors.crt'),Path('/etc/ssl/private/pidoors.key')]
    paths.append(WEB_CA.resolve())
    paths += [p for p in (Path('/etc/pidoors'),Path('/opt/pidoors')) if p.exists()]
    run('tar','--acls','--xattrs','-czf',folder/'server.tgz','-C','/',*[p.relative_to('/') for p in paths])
    run('tar','-tzf',folder/'server.tgz',stdout=subprocess.DEVNULL)
    shutil.copy2(API,folder/'api.php')
    shutil.copy2(UI/'index.html',folder/'index.html')
    with (folder/'SHA256SUMS').open('xb') as out:
        run('sha256sum','database.sql.gz','server.tgz','api.php','index.html',cwd=folder,stdout=out)
    run('sha256sum','-c','SHA256SUMS',cwd=folder)


def atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        f.write(data)
    try:
        if path.exists():
            previous = path.stat()
            os.chown(temp,previous.st_uid,previous.st_gid)
            shutil.copymode(path,temp)
        else:
            temp.chmod(0o644)
        os.replace(temp,path)
    finally:
        temp.unlink(missing_ok=True)


def check_backup(folder):
    require(folder and folder.resolve().parent==BACKUPS and re.fullmatch(r'pidoors-m58-\d{8}T\d{6}Z',folder.name),
            'Specify exact backup folder')
    run('sha256sum','-c','SHA256SUMS',cwd=folder)


def rollback(folder):
    check_backup(folder)
    require((folder/'started').read_text()==digest(ROOT/'SHA256SUMS'), 'Wrong backup or release')
    FLAG.unlink(missing_ok=True)
    for target, new in [(API,hook((folder/'api.php').read_bytes())), (UI/'index.html',(ROOT/'ui/index.html').read_bytes())]:
        old = (folder/target.name).read_bytes()
        require(target.read_bytes() in (old,new),'Changed file. Review manually.')
        if target.read_bytes()!=old:
            atomic(target,old)
    if MOBILE.exists():
        require(not MOBILE.is_symlink(), 'Unexpected path')
        MOBILE.rename(MOBILE.parent/('mobile-disabled-'+folder.name))
    run('systemctl','reload','php8.4-fpm')
    print('Original routes and UI restored. Additive data and audit preserved.')


def apply(folder):
    check_backup(folder)
    preflight()
    require(API.read_bytes()==(folder/'api.php').read_bytes() and
            (UI/'index.html').read_bytes()==(folder/'index.html').read_bytes(),'Files changed since backup')
    patched = hook(API.read_bytes())
    with tempfile.NamedTemporaryFile() as lint:
        lint.write(patched)
        lint.flush()
        run('php','-l',lint.name)
    migrate(True)
    with (folder/'started').open('x') as marker:
        marker.write(digest(ROOT/'SHA256SUMS'))
    try:
        MOBILE.mkdir()
        MOBILE.chmod(0o755)
        for path in (ROOT/'mobile').iterdir():
            atomic(MOBILE/path.name,path.read_bytes())
        for path in (ROOT/'ui/assets').iterdir():
            dest = UI/'assets'/path.name
            require(not dest.is_symlink() and (not dest.exists() or digest(dest)==digest(path)), 'Asset collision')
            if not dest.exists():
                atomic(dest,path.read_bytes())
        atomic(API,patched)
        run('systemctl','reload','php8.4-fpm')
        atomic(FLAG,b'0058.1\n')
        for attempt in range(5):
            try:
                probe()
                break
            except Exception:
                if attempt==4:
                    raise
                time.sleep(1)
        atomic(UI/'index.html',(ROOT/'ui/index.html').read_bytes())
        print('Installed. Validate Cards and enrollment before any native build.')
    except BaseException:
        rollback(folder)
        raise


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action',choices=['check','backup','apply','verify','rollback'])
    parser.add_argument('folder',nargs='?',type=Path)
    parser.add_argument('--web-ca',type=Path,help='Absolute public Web CA PEM path')
    args = parser.parse_args()
    if args.action!='rollback':
        if not args.web_ca:
            parser.error('--web-ca is required except for rollback')
        WEB_CA = args.web_ca
        web_context(WEB_CA)
    require(os.geteuid()==0 and os.uname().nodename.split('.')[0]=='pidoors-srv01','Wrong host or user')
    os.umask(0o077)
    import fcntl
    lock = open('/run/lock/pidoors-mobile-0058.lock','w')
    fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
    run('sha256sum','-c','SHA256SUMS',cwd=ROOT)
    listed = {line.split('  ',1)[1] for line in (ROOT/'SHA256SUMS').read_text().splitlines()}
    require({p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file()}==listed|{'SHA256SUMS'},
            'Unexpected release file. Use a clean extraction with python3 -B.')
    print('Source revision:',(ROOT/'SOURCE_REVISION').read_text().strip())
    for sub in (ROOT/'mobile',ROOT/'ui/assets'):
        require(all(p.is_file() and not p.is_symlink() and p.relative_to(ROOT).as_posix() in listed
                    for p in sub.iterdir()),'Unlisted release file')
    if args.action=='check':
        preflight()
    elif args.action=='backup':
        preflight()
        backup()
    elif args.action=='apply':
        apply(args.folder)
    elif args.action=='verify':
        require(migrate()==10 and FLAG.is_file(),'Incomplete upgrade')
        probe()
        print('Ledger, HTTPS and anonymous denials OK')
    else:
        rollback(args.folder)
