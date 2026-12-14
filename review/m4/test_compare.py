import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import compare


class Candidate(unittest.TestCase):
    def setUp(self):
        here = Path(__file__).resolve().parent
        self.base = json.loads((here / "m4-baseline.json").read_bytes())
        self.assertEqual(len(self.base["pods"]), 108)
        self.commit = "a" * 40
        self.build = dict(commit=self.commit, workflowCommit=self.commit,
                          workflowSHA256="b" * 64, packageLockSHA256=self.base["packageLockSHA256"])
        self.pods = [{"name": k, "version": v} for k, v in self.base["pods"].items()]
        self.frameworks = {k: {"arm64SHA256": v} for k, v in self.base["releaseSHA256"].items()}
        self.frameworks.update({k: {"arm64SHA256": "c" * 64} for k in self.base["identityOnly"]})

    def diff(self):
        return compare.differences(self.base, self.build, self.pods, self.frameworks, self.commit, "b" * 64)

    def test_no_native_delta(self):
        self.pods.append(dict(name="React-Core/Test", version="0.88.2"))
        self.assertEqual(self.diff(), [])

    def test_native_deltas(self):
        self.pods.pop()
        self.pods[0]["version"] = "0"
        self.pods.append(dict(name="PrivateName", version="1"))
        found = self.diff()
        self.assertEqual(len(found), 3)
        self.assertNotIn("PrivateName", str(found))

    def test_release_hash_and_presence(self):
        self.frameworks["ExpoFont"]["arm64SHA256"] = "0" * 64
        del self.frameworks["React"]
        self.assertEqual(len(self.diff()), 3)

    def test_wrong_revision(self):
        self.build["workflowCommit"] = "d" * 40
        self.assertIn("source or workflow revision", self.diff())

    def test_evidence_tampering(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            wf = Path(__file__).resolve().parents[2] / ".github/workflows/ios-lab.yml"
            self.build["workflowSHA256"] = hashlib.sha256(wf.read_bytes()).hexdigest()
            payload = {"build.json": self.build, "pods.json": self.pods,
                       "frameworks.json": {"frameworks": self.frameworks},
                       "Podfile.lock": {}, "npm.json": {}, "delivery.json": {}, "sbom.cdx.json": {}}
            sums = []
            for name, obj in payload.items():
                raw = json.dumps(obj).encode()
                (root / name).write_bytes(raw)
                sums.append(hashlib.sha256(raw).hexdigest() + "  " + name)
            (root / "SHA256SUMS").write_text("\n".join(sums))
            self.assertEqual(compare.compare(root, self.commit), [])
            (root / "pods.json").write_text("[]")
            with self.assertRaises(ValueError):
                compare.compare(root, self.commit)
