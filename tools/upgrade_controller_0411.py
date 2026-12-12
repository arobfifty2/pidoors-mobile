"""Offline 0.4.11 TLS transition. Run only on a stopped, backed-up controller."""

import argparse
import json
import os
from pathlib import Path
import ssl
import tempfile

SOURCE = Path(__file__).resolve().parents[1] / 'pidoors'
UPDATER = 'pidoors-update.sh'
HELPER = 'db_tls.py'
DAEMON = 'pidoors.py'


def upgrade(target, source=SOURCE):
    """Stage beside the destination so each os.replace is atomic."""
    if (target / 'VERSION').read_text().strip() != '0.4.11':
        raise ValueError('Expected an existing 0.4.11 controller')
    if (source.parent / 'VERSION').read_text().strip() != '0.4.11':
        raise ValueError('Use the reviewed 0.4.11 TLS patch checkout')
    for name in (DAEMON, UPDATER, HELPER):
        if (target / name).is_symlink() or (source / name).is_symlink():
            raise ValueError(f'Refusing symlink: {name}')
    if not all((target / name).is_file() for name in (DAEMON, UPDATER)):
        raise ValueError('Incomplete controller installation')
    conf = target / 'conf'
    zone = json.loads((conf / 'zone.json').read_text())['zone']
    if not json.loads((conf / 'config.json').read_text()).get(zone, {}).get('sqladdr'):
        raise ValueError('Missing controller database configuration')
    ssl.create_default_context(cafile=str(conf / 'ca.pem'))

    with tempfile.TemporaryDirectory(dir=target, prefix='.tls-stage-') as temp:
        stage = Path(temp)
        for name in (UPDATER, HELPER, DAEMON):
            content = (source / name).read_bytes()
            if not content.strip():
                raise ValueError(f'Empty source file: {name}')
            if name.endswith('.py'):
                compile(content, name, 'exec')
            (stage / name).write_bytes(content)
            (stage / name).chmod(0o644 if name == HELPER else 0o755)

        # The helper is new in this patch. Reject an unrelated local module.
        helper = target / HELPER
        if helper.exists() and helper.read_bytes() != (stage / HELPER).read_bytes():
            raise ValueError('Unexpected existing db_tls.py, review manually')

        # Disable the legacy updater first. Never restore upstream downloads
        # after a partial failure. The old daemon ignores a staged helper.
        os.replace(stage / UPDATER, target / UPDATER)
        os.replace(stage / HELPER, helper)
        os.replace(stage / DAEMON, target / DAEMON)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', required=True, type=Path,
                        help='Offline controller directory containing VERSION and conf/')
    upgrade(parser.parse_args().target.resolve())
    print('TLS patch installed. No service or database operations performed.')
