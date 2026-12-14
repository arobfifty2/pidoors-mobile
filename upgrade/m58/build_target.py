"""Package after checking source revision and building the normal locked portal."""
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
import tarfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = 'e55a74f96efc878a54344756c301d9e8681e24559d1acbad8780b42332a612e8'


def digest(b):
    return sha256(b).hexdigest()


def build(original, rev, output):
    if not re.fullmatch('[a-f0-9]{40}', rev) or digest(original.read_bytes()) != BASE:
        raise ValueError('Check revision and original deployment archive')
    with tarfile.open(original) as t:
        old = {m.name.split('/', 1)[1]: digest(t.extractfile(m).read()) for m in t
               if m.isfile() and m.name.startswith(('pidoors-m58/mobile/', 'pidoors-m58/ui/'))}
    ui = ROOT / 'pidoors-ui/dist'
    files = {'mobile/' + name: (ROOT / 'pidoorserv/includes/mobile' / name).read_bytes()
             for name in ['routes.php', 'history.php']}
    for name in ['Lifecycle.php', 'rules.json']:
        if digest((ROOT / 'pidoorserv/includes/mobile' / name).read_bytes()) != old['mobile/' + name]:
            raise ValueError(name)
    for p in [ui / 'index.html', *(ui / 'assets').iterdir()]:
        if not p.is_file():
            continue
        name = 'ui/' + p.relative_to(ui).as_posix()
        if digest(p.read_bytes()) != old.get(name):
            if name != 'ui/index.html' and not re.fullmatch(r'ui/assets/(index|MobileLab)-[\w-]+\.js', name):
                raise ValueError(name)
            files[name] = p.read_bytes()
    if len(files) != 5 or not all(Path(k).name.encode() in b''.join(files.values())
                                  for k in files if k.endswith('.js')):
        raise ValueError('Review portal build output')
    inv = dict(baseline=old, payload={k: digest(v) for k, v in files.items()})
    files['inventory.json'] = json.dumps(inv, indent=2, sort_keys=True).encode() + b'\n'
    files['SOURCE_REVISION'] = (rev + '\n').encode()
    for name in ('target.py', 'DEPLOY.md'):
        files[name] = (HERE / name).read_bytes()
    files['SHA256SUMS'] = ''.join(f'{digest(files[k])}  {k}\n' for k in sorted(files)).encode()
    path = output / f'pidoors-m58-targeted-{rev[:12]}.tar.gz'
    with path.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode='w') as t:
            for name, data in sorted(files.items()):
                item = tarfile.TarInfo('m58-targeted/' + name)
                item.size = len(data)
                t.addfile(item, io.BytesIO(data))
    checksum = digest(path.read_bytes()) + '  ' + path.name + '\n'
    path.with_suffix('.gz.sha256').write_bytes(checksum.encode())
    print(checksum)


if __name__ == '__main__':
    build(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]))
