"""Offline job adapter for a future approved M4 build, separate from incident review."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import sys


# Independently count original ARM64 file digests from run 49199638292.
# Identity and path checks remain in the separate pinned inspector.
BASELINE = {
    "ExpoFileSystem": "28d8026db84da44716687956e23cf5f78ee494876a736a6096cd10662ee706ed",
    "ExpoFont": "aeece8668d4b84a8175b5d04267da9afb85d2ab678a95bdfa756871b4bab3d23",
    "ExpoModulesCore": "28fded9ecad6d5732e5ad52ff5a994b3c8f7d7e86b60f0960bd0e3bc23b9b1bf",
    "ExpoModulesJSI": "9fcb86b23a00bb92415cd350ed627fef57bd990d3b69682776cd84796a45d54b",
    "ExpoModulesWorklets": "57ea193df22805396026fbfa7ac45427bf508f707aa3a8247a26bf60986f82bf",
    "React": "5c44df132abd84dc0a2d3d33af3b1c288c8cb806ec4aa889fb2a31f07ff4a4d0",
    "ReactNativeDependencies": "22714e51389ca88f44cc38ea1466e21dcb2a9f9b32123468bcd9ba615ca19c78",
    "hermesvm": "5c91a78e33e5303f195c6879599cd1999bdf17092e8cef7d7f7eab4ebfe20bdd"
}


def compare_files(folder, report):
    counts = dict.fromkeys(BASELINE.values(), 0)
    for path in folder.iterdir():
        if path.name.isdecimal() and not path.is_symlink() and path.is_file():
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            if digest in counts:
                counts[digest] += 1
    matches = sum(n == 1 for n in counts.values())
    report(f"Independent M4 framework digest matches {matches}/8. Review paths separately.")
    if matches != 8:
        raise ValueError("HOLD framework baseline drift")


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
        try:
            verify(review, Path("incoming"), root, os.environ["ZIP_HASH"], os.environ["IPA_HASH"])
        finally:
            if (root / "expanded").is_dir():
                compare_files(root / "expanded", review.report)
    except Exception:
        review.report("**HOLD** · Incomplete scan or findings require independent review.")
        sys.exit(1)
    finally:
        if root.exists():
            shutil.rmtree(root)
        review.report("Installation requires recorded human approval even when all automated checks pass.")
