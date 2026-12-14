import io
import plistlib
import unittest
from zipfile import ZipFile
import release_gate as gate


class Employee(unittest.TestCase):
    def package(self, extra=b'', identifier='com.arobfifty2.pidoors.employeelab'):
        file = io.BytesIO()
        with ZipFile(file, 'w') as z:
            z.writestr(gate.APP+'Info.plist', plistlib.dumps(dict(
                CFBundleIdentifier=identifier, CFBundleDisplayName='PiDoors Lab',
                NSLocalNetworkUsageDescription='Connect to the isolated PiDoors lab for synthetic enrollment and status updates.')))
            z.writestr(gate.APP+'main.jsbundle', gate.ORIGIN+b' View invitation Leave profile '+extra)
        gate.inspect(file)

    def test_employee(self):
        self.package()

    def test_refuse(self):
        for marker in (*gate.DENY, b'f'*48, b'-----BEGIN PRIVATE KEY-----'):
            with self.subTest(marker=marker), self.assertRaises(ValueError):
                self.package(marker)
        with self.assertRaises(ValueError):
            self.package(identifier='com.arobfifty2.pidoors.simulation')

    def test_independent_digests(self):
        import hashlib
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import validate_delivery as delivery
        baseline = {str(i): hashlib.sha256(bytes([i])).hexdigest() for i in range(8)}
        with TemporaryDirectory() as root, patch.object(delivery, 'BASELINE', baseline):
            folder = Path(root)
            for i in range(8):
                (folder / str(i)).write_bytes(bytes([i]))
            delivery.compare_files(folder, lambda _: None)
            (folder / '0').write_bytes(bytes([1]))
            with self.assertRaises(ValueError):
                delivery.compare_files(folder, lambda _: None)
