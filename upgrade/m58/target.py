"""Debian 13. Only the M5.8 history follow-up, never the full installer."""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import ssl
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
M = Path('/var/www/pidoors/includes/mobile')
U = Path('/var/www/pidoors-ui')
STATE = Path('/root/pidoors-m58-history')
ROUTE, INDEX = 'mobile/routes.php', 'ui/index.html'
HISTORY = 'mobile/history.php'


def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    require(path.resolve() == path and not path.is_symlink(), f'Unsafe path {path}')
    if not path.exists():
        return None
    require(path.is_file() and path.stat().st_nlink == 1, f'Expected regular file {path}')
    return sha(path.read_bytes())


def dest(name):
    folder, rel = name.split('/', 1)
    return {'mobile': M, 'ui': U}[folder] / rel


def sync(folder):
    if os.name == 'posix':
        fd = os.open(folder, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def publish(path, data, template=None):
    # Never leave a readable PHP source temporary file in a public document root.
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".m58-", suffix=path.suffix, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
        if os.name == 'posix':
            if template:
                st = template.stat()
                os.fchown(f.fileno(), st.st_uid, st.st_gid)
                os.fchmod(f.fileno(), st.st_mode & 0o777)
            else:
                os.fchmod(f.fileno(), 0o644)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    sync(path.parent)


def reload_php():
    subprocess.run(['systemctl', 'reload', 'php8.4-fpm'], check=True, timeout=60)


def probe(ca, index):
    require(ca and ca.is_absolute() and not ca.resolve().is_relative_to('/etc/mysql'),
            'Supply the absolute dedicated Web CA path')
    pem = ca.read_text('ascii').strip()
    require(re.fullmatch(r'-----BEGIN CERTIFICATE-----[A-Za-z0-9+/=\s]+-----END CERTIFICATE-----', pem),
            'Expected one public certificate')
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.verify_flags |= ssl.VERIFY_X509_STRICT
    ctx.hostname_checks_common_name = False
    ctx.load_verify_locations(cadata=pem)
    require(ctx.cert_store_stats()['x509_ca'] == 1, 'Expected a CA')
    path = '/api/v1/admin/employees/1/events'
    for url, headers, code in [('/', {}, 200), (path, {}, 401),
                               (path, {'Authorization': 'Bearer synthetic-probe'}, 403)]:
        c = http.client.HTTPSConnection('192.168.0.195', timeout=8, context=ctx)
        try:
            c.request('GET', url, headers=headers)
            r = c.getresponse()
            require(r.status == code, f'Expected {code}, got {r.status} for {url}')
            data = r.read(1048576)
            if code == 200:
                require(sha(data) == index, 'Unexpected served portal')
            elif code == 403:
                require(json.loads(data).get('error') == 'session-only', 'Check FastCGI Authorization')
        finally:
            c.close()


class Update:
    def __init__(self):
        manifest = ROOT / 'SHA256SUMS'
        self.release = digest(manifest)
        for line in manifest.read_text().splitlines():
            h, name = line.split('  ')
            require(digest(ROOT / name) == h, 'Package mismatch ' + name)
        inv = json.loads((ROOT / 'inventory.json').read_bytes())
        self.old, self.new = inv['baseline'], inv['payload']
        self.steps = [HISTORY, *sorted(set(self.new) - {HISTORY, ROUTE, INDEX}), ROUTE, INDEX]
        self.journal = STATE / 'original.json'

    def inspect(self, expected):
        for name, value in expected.items():
            require(digest(dest(name)) == value, 'Unexpected file ' + name)

    def baseline(self):
        self.inspect(self.old)
        original = dict(self.old)
        for name in self.new.keys() - self.old.keys():
            original[name] = digest(dest(name))
            require(original[name] in (None, self.new[name]), 'Collision ' + name)
        return original

    def snapshot(self):
        if self.journal.exists():
            require(digest(self.journal) == (STATE / 'original.sha256').read_text('ascii'),
                    'Damaged recovery inventory')
            record = json.loads(self.journal.read_bytes())
            require(record['release'] == self.release, 'Use the original verified package')
            for name in (INDEX, ROUTE):
                require(digest(STATE / Path(name).name) == self.old[name], 'Bad backup ' + name)
            original = record['original']
            require(original.keys() == (self.old | self.new).keys() and
                    all(original[k] == v for k, v in self.old.items()) and
                    all(original[k] in (None, self.new[k]) for k in self.new.keys() - self.old.keys()),
                    'Invalid recovery inventory')
            return original
        return None

    def rollback(self):
        orig = self.snapshot()
        require(orig, 'No published backup. Check baseline before continuing.')
        for name, old in orig.items():
            require(digest(dest(name)) in (old, self.new.get(name, old)), 'Drift ' + name)
        publish(STATE / "phase", b"restoring")
        for name in (INDEX, ROUTE):
            backup = STATE / Path(name).name
            publish(dest(name), backup.read_bytes(), backup)
        reload_php()
        for name in self.steps:
            if orig[name] is None and digest(dest(name)) == self.new[name]:
                dest(name).unlink()
                sync(dest(name).parent)
        self.inspect(orig)
        publish(STATE / 'phase', b'restored')

    def run(self, action, ca):
        if action == 'rollback':
            return self.rollback()
        orig = self.snapshot()
        current = self.old | self.new
        if action == 'verify' or (orig and (STATE / 'phase').read_bytes() == b'complete'):
            self.inspect(current)
            return probe(ca, current[INDEX])
        before = self.baseline()
        if orig:
            require((STATE / 'phase').read_bytes() == b'restored' and orig == before,
                    'Run rollback before retry')
        probe(ca, before[INDEX])
        if action == 'check':
            return
        if not orig:
            for name in (INDEX, ROUTE):
                publish(STATE / Path(name).name, dest(name).read_bytes(), dest(name))
            publish(STATE / 'phase', b'prepared')
            data = json.dumps(dict(original=before, release=self.release)).encode()
            publish(STATE / 'original.sha256', sha(data).encode())
            publish(self.journal, data)
            self.snapshot()
        publish(STATE / 'phase', b'applying')
        try:
            for name in self.steps:
                path = dest(name)
                require(digest(path) == before[name], 'Concurrent change ' + name)
                if before[name] != self.new[name]:
                    publish(path, (ROOT / name).read_bytes(), path if before[name] else None)
                if name == ROUTE:
                    reload_php()
            self.inspect(current)
            probe(ca, current[INDEX])
            publish(STATE / 'phase', b'complete')
        except Exception:
            self.rollback()
            raise


if __name__ == '__main__':
    import fcntl
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['check', 'apply', 'verify', 'rollback'])
    parser.add_argument('--web-ca', type=Path)
    args = parser.parse_args()
    require(os.geteuid() == 0, 'Use root')
    os.umask(0o077)
    STATE.mkdir(mode=0o700, exist_ok=True)
    require(STATE.resolve() == STATE and STATE.stat().st_uid == 0 and
            not STATE.stat().st_mode & 0o077, 'Unsafe backup directory')
    with (STATE / 'lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        update = Update()
        if args.action != 'rollback':
            require((M / 'enabled').is_file() and
                    b'/includes/mobile/routes.php' in (M.parents[1] / 'api.php').read_bytes(),
                    'Expected the existing M5.8 installation')
            for file in (HISTORY, ROUTE):
                subprocess.run(['php', '-l', ROOT / file], check=True)
            subprocess.run(['nginx', '-t'], check=True)
        update.run(args.action, args.web_ca)
        print(args.action, 'OK')
