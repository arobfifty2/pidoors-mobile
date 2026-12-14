"""Use the existing M5.3 test process only. No host, user or DSN inputs."""
from pathlib import Path
import os, runpy, subprocess, sys, tempfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import install as upgrade

def exercise(cmd,env,tmp):
    client=bin_dir/('mariadb.exe' if os.name=='nt' else 'mariadb')
    def sql(query):
        return subprocess.run([client,'--defaults-file='+str(tmp/'db.cnf'),'--host=127.0.0.1',
            '--port='+env['M53_PORT'],'--protocol=tcp','--batch','--skip-column-names','access'],
            input=query,text=True,capture_output=True,timeout=20,check=True).stdout.strip()
    print('MariaDB',sql('SELECT VERSION()'),flush=True)
    def interrupt(prefix):
        def step(query):
            value=sql(query)
            if query.startswith(prefix):
                raise InterruptedError()
            return value
        upgrade.sql=step
        try:
            upgrade.migrate(True)
        except InterruptedError:
            print('Interrupted after',prefix,flush=True)
        else:
            raise RuntimeError('Missing interruption')
        finally:
            upgrade.sql=sql
    interrupt('INSERT INTO m58_migrations')
    interrupt('CREATE TABLE m52_credentials ')
    assert upgrade.migrate()==5
    upgrade.migrate(True)
    assert upgrade.migrate()==10
    upgrade.migrate(True)
    print('PASS resume before and after auto-committing DDL, repeat migration',flush=True)
    api=(ROOT/'pidoorserv/api.php').read_text(encoding='utf8')
    helpers=api[api.index('function json_error('):api.index('\n}',api.index('function require_csrf('))+2]
    (tmp/'auth.php').write_text('<?php\n'+helpers,encoding='utf8')
    for case in ('admin','viewer','disabled','csrf','lifecycle'):
        out=subprocess.run(cmd+[HERE/'maria.php',case],cwd=tmp,env=env,check=True,
                           capture_output=True,text=True,timeout=30)
        expected={'viewer':'Forbidden','disabled':'Forbidden','csrf':'Invalid CSRF token'}.get(case,'PASS')
        assert expected in out.stdout,(case,out.stdout[:100])
        print('PASS',case,flush=True)
    assert upgrade.migrate()==10
    import json, shutil
    shutil.copytree(ROOT/'pidoorserv/includes/mobile',tmp/'mobile')
    (tmp/'mobile/enabled').write_text('0058.1')
    def endpoint(case,cursor=''):
        return subprocess.run(cmd+[HERE/'maria.php','history-'+case,cursor],cwd=tmp,env=env,
                              capture_output=True,text=True,check=True,timeout=30).stdout.strip()
    for case in ('anonymous','viewer','disabled','bearer'):
        assert endpoint(case)==('DENIED 401' if case=='anonymous' else 'DENIED 403'),case
    for case in ('first','other'):
        cursor=''
        for size in (10,10,5):
            count,cursor=json.loads(endpoint(case,cursor))
            assert count==size and bool(cursor)==(size==10)
    print('PASS history route: 401, three 403 cases, two fictional employees scoped to 10/10/5 pages each',flush=True)
    sql('ALTER TABLE m58_profiles ADD COLUMN unexpected INT')
    try:
        upgrade.migrate(True)
    except RuntimeError as e:
        assert 'drift' in str(e)
        print('PASS schema drift refusal')
    else:
        raise RuntimeError('Accepted drift')

if __name__=='__main__':
    if not __debug__: raise RuntimeError('Enable assertions')
    bin_dir=Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory(prefix='m58-test-') as tmp:
        runpy.run_path(str(ROOT/'review/m53/run.py'))['run'](
            bin_dir,Path(sys.argv[2]).resolve(),Path(tmp),lab=exercise,integration=True)
