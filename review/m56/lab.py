"""Use the existing isolated M5.5 listeners and portal, selecting the M4 employee UI."""
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
lab = runpy.run_path(str(HERE.parent / 'm55/lab.py'))


def exercise(cmd, env, tmp):
    if len(sys.argv) == 4:
        preview = HERE.parents[1] / 'prototypes/mobile-diagnostic/preview-dist/employee.js'
        if not preview.is_file():
            raise RuntimeError('Run node review/m56/preview.cjs first')
    lab['main'](cmd, dict(env, M56_PREVIEW='1'), tmp, browser=HERE / 'browser.cjs')


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4) or (len(sys.argv) == 4 and sys.argv[3] not in ('--preview', '--browser')):
        sys.exit('Pass MariaDB bin directory and PHP executable, optionally --preview or --browser')
    try:
        with tempfile.TemporaryDirectory(prefix='m56-') as folder:
            lab['LAB']['run'](Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(folder), lab=exercise)
    except KeyboardInterrupt:
        pass
