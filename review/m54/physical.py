"""Isolated route-body test. No production config or physical writes."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
run = runpy.run_path(str(here.parent/'m53/run.py'))['run']


def test(cmd, env, tmp):
    subprocess.run(cmd + [here/'physical.php'], env=env, check=True, timeout=30)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='cards-probe-') as tmp:
        run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(tmp),
            lab=test, temporary_cards=True)
