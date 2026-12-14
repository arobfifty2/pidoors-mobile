"""One fixed GitHub artifact. No external submissions or public file artifacts."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

REPO = "arobfifty2/pidoors-mobile"
COMMIT = "ed2ad4d35a15b39e5712885a98a5cbe77b5cac35"
RUN = 49183485321
ARTIFACT = 16705862247
SIZE = 9348548
ZIP = "8292b9d0eb7a47851a35bcb66bab3a5cd77edcdb0448ca7a3d142daf6d17b0cc"
IPA = "cf3213623be46027ade371970ae4e258c0721d1f6645839af02b8637dcd16e64"
# Linux amd64 manifests. ClamAV 1.5.5 and Python 3.13 slim Bookworm.
AV = "clamav/clamav@sha256:ca5bf3e02432df21b3896d62117c6fe1458bc40a509bed8ef82c6e308a2144c4"
PY = "python@sha256:1284ed9f6807edb3fb05db99bce501971395b964ea445bc6d19d4eb5712ffeb6"
DB = "m4-definitions:/var/lib/clamav"


def report(line):
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as out:
        print(line, file=out)


def require(ok):
    if not ok:
        raise ValueError()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def acquire(root):
    report(f"## Original M4 · run {RUN} / artifact {ARTIFACT}\n\nCommit `{COMMIT}`\n")
    client = urllib.request.build_opener(NoRedirect)

    def api(path):
        req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/actions/{path}",
                                     headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"]})
        return client.open(req, timeout=40)

    with api(f"runs/{RUN}") as res:
        run = json.load(res)
    require(run["id"] == RUN and run["repository"]["full_name"] == REPO
            and run["head_sha"] == COMMIT and run["conclusion"] == "success"
            and run["run_attempt"] == 1 and run["event"] == "workflow_dispatch")
    with api(f"runs/{RUN}/artifacts") as res:
        meta, = [a for a in json.load(res)["artifacts"] if a["id"] == ARTIFACT]
    require(not meta["expired"] and meta["size_in_bytes"] == SIZE
            and meta["digest"] == "sha256:" + ZIP and meta["workflow_run"]["id"] == RUN
            and meta["workflow_run"]["head_sha"] == COMMIT)
    report("Run, commit, artifact ID, size and metadata digest matched.\n")
    # The API redirects to temporary storage. Never forward Authorization or log URLs.
    try:
        api(f"artifacts/{ARTIFACT}/zip").close()
        raise ValueError()
    except urllib.error.HTTPError as err:
        require(err.code == 302)
        url = err.headers["Location"]
    parsed = urllib.parse.urlsplit(url)
    require(parsed.scheme == "https" and not parsed.username and parsed.hostname.endswith(
        (".blob.core.windows.net", ".actions.githubusercontent.com", ".githubusercontent.com")))
    with client.open(url, timeout=60) as res:
        data = res.read(SIZE + 1)
    digest = hashlib.sha256(data).hexdigest()
    report(f"ZIP · {len(data)} bytes · SHA-256 `{digest}`\n")
    require(len(data) == SIZE and digest == ZIP)
    root.mkdir(mode=0o700)
    (root / "archives").mkdir()
    (root / "archives/original.zip").write_bytes(data)


def docker(*args):
    # Suppress raw tool output, including untrusted paths, in public logs.
    return subprocess.run(["docker", *args], stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, timeout=480, text=True, errors="replace")


def inspect(root):
    archives = root / "archives"
    require(hashlib.sha256((archives / "original.zip").read_bytes()).hexdigest() == ZIP)
    expanded = root / "expanded"
    expanded.mkdir()
    # The private parent stays 0700. The scanner sees only the two bind mounts.
    archives.chmod(0o755)
    (archives / "original.zip").chmod(0o644)
    expanded.chmod(0o755)
    for image in (AV, PY):
        require(docker("pull", image).returncode == 0)
    report(f"Scanner `{AV}` · parser `{PY}`\n")
    refresh = docker("run", "--rm", "-v", DB, "--entrypoint", "freshclam", AV, "--stdout")
    if refresh.returncode != 0 or "OUTDATED" in refresh.stdout.upper():
        report("FreshClam refresh failed or reported an outdated engine. No clearance.")
        raise ValueError()
    report("FreshClam update succeeded. Maximum signature age 2 days.\n")
    isolated = ["run", "--rm", "--network=none", "--read-only", "--cap-drop=ALL",
                "--security-opt=no-new-privileges", "--pids-limit=96", "--memory=6g",
                "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=1536m"]
    helper = Path(__file__).with_name("inventory.py").resolve()
    static = docker(*isolated, "--user", f"{os.getuid()}:{os.getgid()}",
                    "-v", f"{helper}:/inventory.py:ro", "-v", f"{archives}:/in:ro",
                    "-v", f"{expanded}:/out", PY, "python", "-I", "-B", "/inventory.py", IPA)
    # Accept only short, indented report lines. Never print raw strings from the app.
    for line in static.stdout.splitlines()[:250]:
        if re.fullmatch(r"REPORT [A-Za-z0-9. :_=/+,-]{1,220}", line):
            report("    " + line[7:])
    report(f"\nStatic review exit {static.returncode} (0 completed, 1 findings, 2 incomplete).\n")
    # Scan even after a failed inspection. Files are mounted read-only.
    scan = docker(*isolated, "--user", "clamav", "-v", DB + ":ro",
                  "-v", f"{archives}:/evidence/archives:ro",
                  "-v", f"{expanded}:/evidence/expanded:ro", "--entrypoint", "clamscan", AV,
                  "--recursive", "--scan-archive=yes", "--fail-if-cvd-older-than=2",
                  "--max-filesize=256M", "--max-scansize=1024M", "--max-files=20000",
                  "--alert-exceeds-max=yes", "--alert-encrypted=yes", "/evidence/archives", "/evidence/expanded")
    lines = {line.strip() for line in scan.stdout.splitlines()}
    for line in sorted(lines):
        if re.fullmatch(r"(Engine version|Known viruses|Scanned files|Infected files|Total errors|Data scanned): [0-9. MB]+", line):
            report("- " + line)
    files = [p for p in root.rglob("*") if p.is_file() and p.stat().st_size]
    ok = sum(f"/evidence/{p.relative_to(root).as_posix()}: OK" in lines for p in files)
    report(f"\nClamAV exit {scan.returncode}. Explicit OK for {ok}/{len(files)} nonempty inputs.\n")
    for line in sorted(lines):
        if re.fullmatch(r"/evidence/(archives/original.zip|expanded/(original.ipa|[0-9]+)): .+ FOUND", line):
            report("- Detection or scanner limit on " + line.split(":")[0])
    require(len(static.stdout.splitlines()) <= 250 and scan.returncode == 0 and ok == len(files) and "Infected files: 0" in lines
            and "Engine version: 1.5.5" in lines and not any("WARNING:" in l or "ERROR" in l for l in lines)
            and static.returncode == 0 and "REPORT Inventory complete" in static.stdout.splitlines()
            and hashlib.sha256((expanded / "original.ipa").read_bytes()).hexdigest() == IPA)
    report("\nChecks completed. Independent human review required before any installation.")


if __name__ == "__main__":
    root = Path(os.environ["RUNNER_TEMP"]) / "m4-original"
    stage = sys.argv[1]
    try:
        if stage == "cleanup":
            if root.exists():
                shutil.rmtree(root)
        else:
            {"acquire": acquire, "inspect": inspect}[stage](root)
    except Exception as error:
        report(f"\n**HOLD** · {stage} incomplete or flagged ({type(error).__name__}).")
        sys.exit(1)
