import contextlib
import hashlib
import io
from pathlib import Path
import plistlib
import struct
from tempfile import TemporaryDirectory
import unittest
import zipfile

import inventory as inv


class Synthetic(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.outer = self.root / "test.zip"
        self.out = self.root / "expanded"
        self.out.mkdir()
        self.files = {
            inv.APP + "Info.plist": plistlib.dumps(dict(
                CFBundleIdentifier="com.arobfifty2.pidoors.simulation",
                CFBundleExecutable="PiDoorsSim", CFBundleSupportedPlatforms=["iPhoneOS"],
                NSBluetoothAlwaysUsageDescription="Synthetic")),
            inv.APP + "PiDoorsSim": struct.pack("<8I", 0xfeedfacf, 0x0100000c, 0, 2, 0, 0, 0, 0),
            inv.APP + "main.jsbundle": b"test fixture",
        }
        self.log = io.StringIO()

    def review(self, override=None):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for name, data in self.files.items():
                z.writestr(name, data)
        with zipfile.ZipFile(self.outer, "w") as z:
            z.writestr(inv.NAME, buf.getvalue())
        with contextlib.redirect_stdout(self.log):
            return inv.inspect(self.outer, self.out, override or hashlib.sha256(buf.getvalue()).hexdigest())

    def test_minimum(self):
        self.assertFalse(self.review())
        self.assertIn("Inventory complete", self.log.getvalue())

    def test_bad_hash(self):
        with self.assertRaises(ValueError):
            self.review("0" * 64)
        self.assertFalse(list(self.out.iterdir()))

    def test_traversal(self):
        self.files["../unexpected"] = b"fixture"
        with self.assertRaises(ValueError):
            self.review()

    def test_symlink(self):
        link = zipfile.ZipInfo(inv.APP + "link")
        link.external_attr = 0o120777 << 16
        self.files[link] = b"test"
        with self.assertRaises(ValueError):
            self.review()

    def test_redaction(self):
        self.files[inv.APP + "personal-name.key"] = b"-----BEGIN PRIVATE KEY-----"
        self.assertTrue(self.review())
        self.assertIn("possible secrets", self.log.getvalue())
        self.assertNotIn("PRIVATE KEY", self.log.getvalue())
        self.assertNotIn("personal-name", self.log.getvalue())

    def test_permission(self):
        key = inv.APP + "Info.plist"
        info = plistlib.loads(self.files[key])
        info["NSCameraUsageDescription"] = "synthetic"
        self.files[key] = plistlib.dumps(info)
        self.assertTrue(self.review())


    def test_identity_does_not_clear_hold(self):
        def command(cmd, value):
            payload = value + b"\0" * (8 - len(value) % 8)
            return struct.pack("<6I", cmd, 24 + len(payload), 24, 0, 0, 0) + payload

        def image(kind, commands):
            return struct.pack("<8I", 0xfeedfacf, 0x0100000c, 0, kind,
                               len(commands), sum(map(len, commands)), 0, 0) + b"".join(commands)

        imports = []
        for ref, name in inv.EXPO_REFS.items():
            imports.append(command(12, ref))
            path = inv.APP + f"Frameworks/{name}.framework/{name}"
            self.files[path] = image(6, [command(13, ref)])
        self.files[inv.APP + "PiDoorsSim"] = image(2, imports)
        self.assertTrue(self.review())
        text = self.log.getvalue()
        for name in inv.EXPO_RELEASE:
            self.assertIn("path and install ID match " + name + " -", text)
            self.assertIn("Exact Expo reference " + name + "\n", text)
        self.assertEqual(text.count("release digest mismatch"), 4)
        self.assertIn("source build - no reference", text)
        self.assertIn("Review unexpected Mach-O 5", text)
        self.assertIn("Review other library references 5", text)

    def test_no_name_disclosure_or_partial_match(self):
        path = inv.APP + "Frameworks/ExpoFont.framework/ExpoFont"
        ident = b"@rpath/ExpoFont.framework/ExpoFont"
        digest = inv.EXPO_RELEASE["ExpoFont"]
        with contextlib.redirect_stdout(self.log):
            inv.describe_expo(1, "private/" + path, 6, [ident], digest)
            inv.describe_expo(2, path, 2, [ident], digest)
            inv.describe_expo(3, path, 6, [b"private/" + ident], digest)
            inv.describe_expo(4, path, 6, [ident, ident], digest)
            inv.describe_expo(5, path, 6, [], digest)
        self.assertEqual(self.log.getvalue(), "")
        with contextlib.redirect_stdout(self.log):
            inv.describe_expo(6, path, 6, [ident], digest)
        self.assertIn("ExpoFont - release digest match", self.log.getvalue())

    def test_link_table(self):
        lib = b"/usr/lib/libSystem.B.dylib\0"
        size = 24 + len(lib)
        data = struct.pack("<8I6I", 0xfeedfacf, 0x0100000c, 0, 2, 1, size, 0, 0, 12, size, 24, 0, 0, 0)
        with self.assertRaises(ValueError):
            inv.macho(data)
        self.assertEqual(inv.macho(data + lib)[1], {lib[:-1]})

from unittest.mock import Mock, patch
import json
import os
import urllib.error
import review


class Pipeline(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "case"
        self.digest = hashlib.sha256(b"test").hexdigest()
        self.log = []
        for ctx in (patch.dict(os.environ, GH_TOKEN="synthetic"),
                    patch.multiple(review, SIZE=4, ZIP=self.digest, IPA=self.digest, report=self.log.append)):
            ctx.start()
            self.addCleanup(ctx.stop)

    def acquire(self, data):
        run = dict(id=review.RUN, repository=dict(full_name=review.REPO), head_sha=review.COMMIT,
                   event="workflow_dispatch", run_attempt=1, conclusion="success")
        item = dict(id=review.ARTIFACT, expired=False, size_in_bytes=4, digest="sha256:" + self.digest,
                    workflow_run=run)
        response = urllib.error.HTTPError("https://api.github.com", 302, "redirect",
                                          {"Location": "https://test.blob.core.windows.net/data"}, None)
        client = Mock()
        client.open.side_effect = [io.BytesIO(json.dumps(run).encode()),
                                   io.BytesIO(json.dumps(dict(artifacts=[item])).encode()),
                                   response, io.BytesIO(data)]
        with patch("urllib.request.build_opener", return_value=client):
            review.acquire(self.root)
        self.assertIsInstance(client.open.call_args.args[0], str)

    def test_zip_mismatch(self):
        with self.assertRaises(ValueError):
            self.acquire(b"oops")
        self.assertFalse(self.root.exists())

    def pipeline(self, coverage):
        self.acquire(b"test")

        def docker(*args):
            result = Mock(returncode=0, stdout="")
            if review.PY in args and "run" in args:
                self.assertIn("--network=none", args)
                (self.root / "expanded/original.ipa").write_bytes(b"test")
                result.stdout = "REPORT Inventory complete"
            if "clamscan" in args:
                self.assertIn("--network=none", args)
                result.stdout = ("Engine version: 1.5.5\nInfected files: 0\n"
                                 "/evidence/archives/original.zip: OK\n" + coverage)
            return result

        with patch.object(review, "docker", docker), patch.multiple(os, getuid=lambda: 1000,
                                                                    getgid=lambda: 1000, create=True):
            review.inspect(self.root)

    def test_incomplete_scan(self):
        with self.assertRaises(ValueError):
            self.pipeline("")

    def test_covered(self):
        self.pipeline("/evidence/expanded/original.ipa: OK")
        self.assertIn("Independent human review", self.log[-1])
