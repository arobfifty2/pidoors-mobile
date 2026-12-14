import json
from pathlib import Path
import plistlib
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from zipfile import ZipFile

import provenance as p
from validate_delivery import verify


LOCK = ("PODS:\n  - Demo (1.0):\n    - Demo/Sub\n  - Demo/Sub (1.0)\n\n"
        "DEPENDENCIES:\n  - Demo (from /Users/sample/work)\n"
        "EXTERNAL SOURCES:\n  Demo:\n    :path: /Users/sample/work\n"
        "SPEC CHECKSUMS:\n  Demo: " + "a" * 40 + "\n\nPODFILE CHECKSUM: " + "b" * 40 +
        "\n\nCOCOAPODS: 1.17.0\n").encode()


class Evidence(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.archive = self.root / "sample.zip"

    def test_lock_inventory(self):
        rows, safe = p.pods(LOCK)
        self.assertEqual([r["name"] for r in rows], ["Demo", "Demo/Sub"])
        self.assertNotIn("Users", safe)
        self.assertIn("SPEC CHECKSUMS", safe)
        self.assertIn("COCOAPODS: 1.17.0", safe)

    def test_sensitive_lock_rejected(self):
        for value in (b"https://example.invalid/x", b"private_token", b"/Users/demo"):
            with self.assertRaises(ValueError):
                p.pods(LOCK.replace(b"Demo", value))

    def test_npm_sbom(self):
        import base64
        item = {"version": "1.0", "resolved": "https://registry.npmjs.org/demo/-/demo.tgz",
                "integrity": "sha512-" + base64.b64encode(bytes(64)).decode()}
        raw = json.dumps({"packages": {"node_modules/demo": item}}).encode()
        bom = p.sbom(p.javascript(raw), p.pods(LOCK)[0])
        self.assertEqual(len({x["bom-ref"] for x in bom["components"]}), 3)
        self.assertNotIn("registry.", json.dumps(bom))
        with self.assertRaises(ValueError):
            p.javascript(raw.replace(b"registry.npmjs.org", b"example.invalid"))

    def fixture(self, labels):
        with ZipFile(self.archive, "w") as z:
            z.writestr(p.APP + "PiDoorsSim", b"app")
            z.writestr(p.APP + "main.jsbundle", b"js")
            for name in labels:
                folder = p.APP + f"Frameworks/{name}.framework/"
                z.writestr(folder + "Info.plist", plistlib.dumps(dict(
                    CFBundleIdentifier="org.example.test", CFBundleVersion="1", CFBundleExecutable=name)))
                z.writestr(folder + name, bytes.fromhex("cffaedfe0c000001"))

    def test_framework_inventory(self):
        self.fixture(p.FRAMEWORKS)
        data = p.frameworks(self.archive)
        self.assertEqual(data["bundleSHA256"], p.sha(b"js"))
        self.assertEqual(set(data["frameworks"]), p.FRAMEWORKS)

    def test_missing_and_extra(self):
        for labels in (p.FRAMEWORKS - {"React"}, p.FRAMEWORKS | {"Other"}):
            self.fixture(labels)
            with self.assertRaises(ValueError):
                p.frameworks(self.archive)

    def test_delivery_rejects_substitution(self):
        self.archive.write_bytes(b"fixture")
        scanner = Mock()
        for digest in ["", "a" * 64]:
            with self.assertRaises(ValueError):
                verify(scanner, self.root, self.root / "stage", digest, "b" * 64)
        scanner.inspect.assert_not_called()

    def test_scanner_hold_propagates(self):
        self.archive.write_bytes(b"fixture")
        scanner = Mock()
        scanner.inspect.side_effect = ValueError()
        with self.assertRaises(ValueError):
            verify(scanner, self.root, self.root / "stage", p.sha(b"fixture"), "b" * 64)
        scanner.inspect.assert_called_once()
        self.assertEqual(scanner.IPA, "b" * 64)

    def test_reject_extra_evidence(self):
        self.archive.write_bytes(b"fixture")
        with patch.dict("os.environ", ZIP_HASH="a" * 64, ARTIFACT_ID="12"):
            with self.assertRaises(ValueError):
                p.finalize(self.root)

    def test_full_evidence(self):
        import base64
        import os
        from contextlib import chdir
        with chdir(self.root):
            self.fixture(p.FRAMEWORKS)
            Path(p.IPA).write_bytes(self.archive.read_bytes())
            Path("ios/Pods").mkdir(parents=True)
            Path("ios/Podfile.lock").write_bytes(LOCK)
            Path("ios/Pods/Manifest.lock").write_bytes(LOCK)
            Path("expo-template-bare-minimum-58.0.39.tgz").write_bytes(b"fixture")
            workflow = Path(p.WORKFLOW)
            workflow.parent.mkdir(parents=True)
            workflow.write_bytes(b"sample")
            item = {"version": "1.0", "resolved": "https://registry.npmjs.org/demo/-/demo.tgz",
                    "integrity": "sha512-" + base64.b64encode(bytes(64)).decode()}
            lock = json.dumps({"packages": {"node_modules/demo": item}}).encode()
            Path("package-lock.json").write_bytes(lock)
            revision = "a" * 40
            values = dict(GITHUB_SHA=revision, GITHUB_WORKFLOW_SHA=revision, GITHUB_RUN_ID="321",
                          GITHUB_RUN_ATTEMPT="1", ImageOS="macos26", ImageVersion="20261208.1",
                          GITHUB_OUTPUT="summary", ZIP_HASH="f" * 64, ARTIFACT_ID="432")
            def command(*args):
                return {"HEAD": revision, "--show-toplevel": str(self.root),
                        "-version": "Xcode 26.6\nBuild version 17F113"}.get(args[-1], "1.0")
            folder = Path("evidence")
            with patch.dict(os.environ, values), patch.object(p, "command", command), \
                    patch.object(p.subprocess, "check_output", side_effect=[b"sample", lock]):
                p.collect(folder)
                p.finalize(folder)
            record = json.loads((folder / "build.json").read_bytes())
            self.assertEqual(record["podfileLockSHA256"], p.sha(LOCK))
            self.assertEqual(record["workflowCommit"], revision)
            self.assertEqual(len((folder / "SHA256SUMS").read_text().splitlines()), 7)
            self.assertNotIn("Users", (folder / "Podfile.lock").read_text())
            self.assertFalse((folder / p.IPA).exists())
