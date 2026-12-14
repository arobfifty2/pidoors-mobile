"""Offline job adapter for a future approved M4 build, separate from incident review."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import sys


def verify(scanner, incoming, root, zip_hash, ipa_hash):
    zip_hash = zip_hash.removeprefix("sha256:")
    for digest in (zip_hash, ipa_hash):
        if not re.fullmatch("[a-f0-9]{64}", digest):
            raise ValueError()
    original, = [p for p in incoming.rglob("*") if p.is_file()]
    if original.is_symlink() or not 0 < original.stat().st_size <= 128 * 1024 * 1024:
        raise ValueError()
    if hashlib.sha256(original.read_bytes()).hexdigest() != zip_hash:
        raise ValueError()
    root.mkdir(mode=0o700)
    (root / "archives").mkdir()
    shutil.copyfile(original, root / "archives/original.zip")
    # Bind independent digest checks to this run only. Never call the historical
    # acquisition path or change the incident workflow's fixed inputs.
    scanner.ZIP = zip_hash
    scanner.IPA = ipa_hash
    scanner.report(f"ZIP SHA-256 {zip_hash} matched. Expected IPA SHA-256 {ipa_hash}.")
    scanner.inspect(root)


if __name__ == "__main__":
    sys.path.insert(0, str(Path("inspector/security/m4").resolve()))
    import review
    root = Path(os.environ["RUNNER_TEMP"]) / "future-lab-review"
    try:
        verify(review, Path("incoming"), root, os.environ["ZIP_HASH"], os.environ["IPA_HASH"])
    except Exception:
        review.report("**HOLD** · Incomplete scan or findings require independent review.")
        sys.exit(1)
    finally:
        if root.exists():
            shutil.rmtree(root)
        review.report("Installation requires recorded human approval even when all automated checks pass.")
