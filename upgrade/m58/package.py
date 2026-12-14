"""Build a minimal Debian upgrade archive on the workstation after npm run build."""
import hashlib
import json
import re
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]


sys.path.insert(0,str(HERE))
from install import auth_fingerprints


def build(dest, revision):
    if not re.fullmatch('[0-9a-f]{40}',revision):
        raise ValueError('Supply the reviewed Git commit SHA')
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        (root/'SOURCE_REVISION').write_bytes((revision+'\n').encode())
        (root/'auth.json').write_bytes(json.dumps(auth_fingerprints(BASE/'pidoorserv'),sort_keys=True).encode())
        def copy(source, name):
            if not source.is_file() or source.is_symlink():
                raise ValueError('Missing or linked source: '+name)
            out = root/name
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_bytes(source.read_bytes())
        for name in ('install.py','permissions.php','0058.1.sql','README.md','CLOSEOUT.md','SECURITY-49226428923.md'):
            copy(HERE/name,name)
        hook = (BASE/'pidoorserv/api.php').read_text(encoding='utf-8')
        start = hook.index('// PiDoors mobile 0058.1.')
        end = hook.index('secure_session_start($config);',start)
        (root/'hook.txt').write_bytes(hook[start:end].encode())
        for name in ('Lifecycle.php','history.php','routes.php','rules.json'):
            copy(BASE/'pidoorserv/includes/mobile'/name,'mobile/'+name)
        dist = BASE/'pidoors-ui/dist'
        copy(dist/'index.html','ui/index.html')
        assets = list((dist/'assets').iterdir())
        if not any(p.name.startswith('MobileLab-') and 'invitationCode' in p.read_text(encoding='utf-8') for p in assets):
            raise ValueError('Build the normal integrated Cards page first')
        for p in assets:
            if not re.fullmatch(r'[\w.-]+\.(js|css|svg|woff2?)',p.name):
                raise ValueError('Unexpected asset')
            copy(p,'ui/assets/'+p.name)
        files = sorted(p for p in root.rglob('*') if p.is_file())
        manifest = root/'SHA256SUMS'
        manifest.write_bytes(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(root).as_posix()+'\n'
                                     for p in files).encode())
        with tarfile.open(dest,'w:gz') as archive:
            for p in files+[manifest]:
                archive.add(p,arcname='pidoors-m58/'+p.relative_to(root).as_posix())
        print(hashlib.sha256(dest.read_bytes()).hexdigest(),dest)


if __name__=='__main__':
    build(Path(sys.argv[1]),sys.argv[2])
