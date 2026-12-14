"""Offline reviewer aid. Read evidence JSON as data, never import code from it."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


def read(folder, name):
    path = folder / name
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError()
    return path.read_bytes()


def differences(base, build, pods, frameworks, commit, workflow_hash):
    issues = []
    if build["commit"] != commit or build["workflowCommit"] != commit:
        issues.append("source or workflow revision")
    if build["workflowSHA256"] != workflow_hash:
        issues.append("workflow file digest")
    if build["packageLockSHA256"] != base["packageLockSHA256"]:
        issues.append("npm lock digest")
    actual = {}
    for pod in pods:
        # CocoaPods install logs show roots. Keep subspecs in pods.json for manual review.
        root = pod["name"].split("/")[0]
        actual.setdefault(root, set()).add(pod["version"])
    for name, version in base["pods"].items():
        if actual.get(name) != {version}:
            issues.append("missing or changed Pod " + name)
    added = set(actual) - base["pods"].keys()
    if added:
        issues.append(f"{len(added)} additional Pod roots")
    expected = set(base["identityOnly"]) | base["releaseSHA256"].keys()
    if set(frameworks) != expected:
        issues.append("framework inventory")
    for name, digest in base["releaseSHA256"].items():
        if frameworks.get(name, {}).get("arm64SHA256") != digest:
            issues.append("release binary " + name)
    for name in base["identityOnly"]:
        if not re.fullmatch("[0-9a-f]{64}", frameworks.get(name, {}).get("arm64SHA256", "")):
            issues.append("missing fingerprint " + name)
    return issues


def compare(directory, commit):
    if not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError()
    here = Path(__file__).resolve().parent
    base = json.loads(read(here, "m4-baseline.json"))
    wf = read(here.parent.parent / ".github/workflows", "ios-lab.yml")
    files = {"build.json", "npm.json", "pods.json", "Podfile.lock", "frameworks.json",
             "delivery.json", "sbom.cdx.json"}
    sums = read(directory, "SHA256SUMS").decode("ascii").splitlines()
    data = {}
    for line in sums:
        digest, name = line.split("  ", 1)
        if name not in files or name in data:
            raise ValueError()
        data[name] = read(directory, name)
        if hashlib.sha256(data[name]).hexdigest() != digest:
            raise ValueError()
    if set(data) != files:
        raise ValueError()
    return differences(base, json.loads(data["build.json"]), json.loads(data["pods.json"]),
                       json.loads(data["frameworks.json"])["frameworks"], commit,
                       hashlib.sha256(wf).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("evidence", type=Path)
    parser.add_argument("approved_commit")
    args = parser.parse_args()
    try:
        findings = compare(args.evidence, args.approved_commit)
    except (ValueError, TypeError, KeyError, AttributeError, OSError):
        sys.exit("HOLD - missing, malformed or inconsistent evidence")
    for item in findings:
        print("REVIEW", item)
    if findings:
        sys.exit("HOLD - reconcile all differences")
    print("Baseline comparison complete. This checks builder claims only. "
          "Compare with the independent inspection and obtain human approval.")
