"""Unsigned, bounded evidence for the M4 lab only. No signing inputs."""
import base64
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys
from zipfile import ZipFile

IPA = "PiDoors-Mobile-unsigned.ipa"
WORKFLOW = ".github/workflows/ios-lab.yml"
APP = "Payload/PiDoorsSim.app/"
FRAMEWORKS = {"React", "ReactNativeDependencies", "hermesvm", "ExpoFileSystem",
              "ExpoFont", "ExpoModulesCore", "ExpoModulesJSI", "ExpoModulesWorklets"}


def require(value):
    if not value:
        raise ValueError("Evidence validation failed")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def atom(value):
    require(re.fullmatch(r"[A-Za-z0-9@._+/-]{1,160}", value))
    require(not value.startswith(("/", "..")) and not re.search(r"gh[pousr]_|github_pat_|AKIA[A-Z0-9]{16}", value))
    return value


def output(folder, name, data):
    (folder / name).write_text(json.dumps(data, sort_keys=True, indent=2) + "\n", encoding="utf8")


def javascript(raw):
    packages = json.loads(raw)["packages"]
    result = []
    for location, item in sorted(packages.items()):
        if not location:
            continue
        name = atom(location.split("node_modules/")[-1])
        version = atom(item["version"])
        require(item["resolved"].startswith("https://registry.npmjs.org/"))
        require(item["integrity"].startswith("sha512-"))
        digest = base64.b64decode(item["integrity"][7:], validate=True).hex()
        require(len(digest) == 128)
        result.append({"name": name, "version": version, "sha512": digest,
                       "dev": bool(item.get("dev")), "optional": bool(item.get("optional"))})
    require(result)
    return result


def pods(raw):
    # Preserve the resolved graph and checksums, omit source URLs and locations.
    text = raw.decode("utf8")
    require(text.startswith("PODS:\n") and "\nDEPENDENCIES:\n" in text)
    graph = text.split("\nDEPENDENCIES:\n", 1)[0].rstrip()
    result = []
    for line in graph.splitlines()[1:]:
        require(re.fullmatch(r"""[ '"A-Za-z0-9_./+():,=~<>!-]+""", line))
        require("://" not in line and "../" not in line and not re.search(r"(^|\s)/", line))
        if line.startswith("  - "):
            record = line[4:].rstrip(":").strip("'\"")
            match = re.fullmatch(r"([^ ]+) \(([^ )]+)\)", record)
            require(match)
            result.append({"name": atom(match[1]), "version": atom(match[2])})
    require(result)
    checks = re.findall(r"^  ([\w.+/-]+): ([a-f0-9]{40})$", text.partition("\nSPEC CHECKSUMS:\n")[2], re.M)
    footer = re.search(r"^PODFILE CHECKSUM: ([a-f0-9]{40})\s+COCOAPODS: ([0-9.]+)\s*$", text, re.M)
    require(checks and footer)
    cleaned = graph + "\n\nSPEC CHECKSUMS:\n" + "".join(f"  {atom(n)}: {h}\n" for n, h in checks)
    cleaned += f"\nPODFILE CHECKSUM: {footer[1]}\n\nCOCOAPODS: {footer[2]}\n"
    require(not re.search(r"gh[pousr]_|github_pat_|PRIVATE KEY|password|token|secret|AKIA[A-Z0-9]{16}", cleaned, re.I))
    return result, cleaned


def sbom(js, native):
    components = []
    for ecosystem, rows in (("npm", js), ("cocoapods", native)):
        for index, item in enumerate(rows):
            row = {"type": "library", "bom-ref": f"{ecosystem}-{index}",
                   "name": item["name"], "version": item["version"],
                   "properties": [{"name": "pidoors:ecosystem", "value": ecosystem}]}
            if ecosystem == "npm":
                row["hashes"] = [{"alg": "SHA-512", "content": item["sha512"]}]
                row["scope"] = "excluded" if item["dev"] else "optional" if item["optional"] else "required"
            components.append(row)
    return {"bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1, "components": components}


def frameworks(ipa):
    records = {}
    with ZipFile(ipa) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)))
        for name in sorted(names):
            match = re.fullmatch(re.escape(APP) + r"Frameworks/([^/]+)\.framework/Info\.plist", name)
            if not match:
                continue
            label = match[1]
            require(label in FRAMEWORKS)
            info = plistlib.loads(archive.read(name))
            require(info["CFBundleExecutable"] == label)
            data = archive.read(name.rsplit("/", 1)[0] + "/" + label)
            require(data[:8] == bytes.fromhex("cffaedfe0c000001"))
            records[label] = {"bundle": atom(info["CFBundleIdentifier"]),
                              "version": atom(info["CFBundleVersion"]), "arm64SHA256": sha(data)}
        require(set(records) == FRAMEWORKS)
        return {"frameworks": records, "appSHA256": sha(archive.read(APP + "PiDoorsSim")),
                "bundleSHA256": sha(archive.read(APP + "main.jsbundle"))}


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def collect(folder):
    env = os.environ
    commit = command("git", "rev-parse", "HEAD")
    require(commit == env["GITHUB_SHA"] == env["GITHUB_WORKFLOW_SHA"])
    workflow = Path(command("git", "rev-parse", "--show-toplevel")) / WORKFLOW
    workflow_bytes = workflow.read_bytes()
    require(workflow_bytes == subprocess.check_output(["git", "show", f"{commit}:{WORKFLOW}"]))
    lock = Path("package-lock.json").read_bytes()
    require(lock == subprocess.check_output(["git", "show", "HEAD:./package-lock.json"]))
    native_lock = Path("ios/Podfile.lock").read_bytes()
    require(native_lock == Path("ios/Pods/Manifest.lock").read_bytes())
    js = javascript(lock)
    native, cleaned = pods(native_lock)
    ipa_hash = sha(Path(IPA).read_bytes())
    xcode = command("xcodebuild", "-version").splitlines()
    require(xcode == ["Xcode 26.6", "Build version 17F113"])
    data = {
        "commit": commit, "workflowCommit": env["GITHUB_WORKFLOW_SHA"],
        "workflow": WORKFLOW, "workflowSHA256": sha(workflow_bytes),
        "run": int(env["GITHUB_RUN_ID"]), "attempt": int(env["GITHUB_RUN_ATTEMPT"]),
        "runner": "macos-26-intel", "image": atom(env["ImageOS"]), "imageVersion": atom(env["ImageVersion"]),
        "arch": atom(command("uname", "-m")), "macOS": atom(command("sw_vers", "-productVersion")),
        "node": atom(command("node", "-v")), "npm": atom(command("npm", "-v")), "xcode": xcode,
        "pods": atom(command("pod", "--version")), "iosSDK": atom(command("xcrun", "--sdk", "iphoneos", "--show-sdk-version")),
        "templateSHA256": sha(Path("expo-template-bare-minimum-58.0.39.tgz").read_bytes()),
        "packageLockSHA256": sha(lock), "podfileLockSHA256": sha(native_lock), "ipaSHA256": ipa_hash,
    }
    folder.mkdir()
    output(folder, "build.json", data)
    output(folder, "npm.json", js)
    output(folder, "pods.json", native)
    output(folder, "sbom.cdx.json", sbom(js, native))
    output(folder, "frameworks.json", frameworks(IPA))
    (folder / "Podfile.lock").write_text(cleaned, encoding="utf8")
    with open(env["GITHUB_OUTPUT"], "a") as out:
        print(f"ipa={ipa_hash}", file=out)


def finalize(folder):
    zip_hash = os.environ["ZIP_HASH"].removeprefix("sha256:")
    require(re.fullmatch("[0-9a-f]{64}", zip_hash))
    output(folder, "delivery.json", {"artifact": int(os.environ["ARTIFACT_ID"]), "zipSHA256": zip_hash})
    expected = {"build.json", "npm.json", "pods.json", "frameworks.json", "sbom.cdx.json", "Podfile.lock", "delivery.json"}
    require({p.name for p in folder.iterdir()} == expected)
    require(all(p.is_file() and not p.is_symlink() for p in folder.iterdir()))
    (folder / "SHA256SUMS").write_text("".join(
        f"{sha((folder / n).read_bytes())}  {n}\n" for n in sorted(expected)), encoding="ascii")


if __name__ == "__main__":
    try:
        {"collect": collect, "finalize": finalize}[sys.argv[1]](Path(os.environ["RUNNER_TEMP"]) / "evidence")
    except Exception:
        sys.exit("HOLD - incomplete or rejected build evidence")
