"""Employee release pre-upload checks. The separate Linux inspector remains mandatory."""
from pathlib import Path
import hashlib
import plistlib
import re
from zipfile import ZipFile

APP = 'Payload/PiDoorsSim.app/'
ORIGIN = b'https://192.168.0.195'
DENY = (b'employee.pidoors.test:8443',b'Simulation Lab', b'/api/v1/admin', b'Invite employee', b'Issue credential',
        b'Reinstate credential', b'createSimulator', b'EXPO_PUBLIC_LAB_PROFILE')
SENSITIVE = re.compile(rb'-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----|Bearer [a-f0-9]{48}|'
                       rb'(?:AKIA|ASIA)[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{32,}|'
                       rb'(?<![a-f0-9])[a-f0-9]{48}(?![a-f0-9])')


def check(ok):
    if not ok:
        raise ValueError('HOLD employee package mismatch or sensitive marker')


def inspect(ipa):
    with ZipFile(ipa) as z:
        names = z.namelist()
        check(len(set(names)) == len(names))
        info = plistlib.loads(z.read(APP + 'Info.plist'))
        check(info['CFBundleIdentifier'] == 'com.arobfifty2.pidoors.employeelab')
        check(info['CFBundleDisplayName'] == 'PiDoors Lab')
        check(info['NSLocalNetworkUsageDescription'] == 'Connect to the isolated PiDoors lab for synthetic enrollment and status updates.')
        ats = info.get('NSAppTransportSecurity', {})
        check(not any(ats.get(k) for k in ('NSAllowsArbitraryLoads', 'NSExceptionDomains',
                                            'NSAllowsArbitraryLoadsInWebContent')))
        js = z.read(APP + 'main.jsbundle')
        check(all(token in js for token in (ORIGIN, b'View invitation', b'Leave profile')))
        check(not any(token in js for token in DENY))
        for name in names:
            check(not Path(name).name.startswith('.env'))
            check(not name.lower().endswith(('.p12', '.pfx', '.key', '.pem', '.mobileprovision')))
            check(not SENSITIVE.search(z.read(name)))


if __name__ == '__main__':
    check(hashlib.sha256(Path('package-lock.json').read_bytes()).hexdigest() ==
          'f54f1067b063833f8767832e58aa65f30f2c887dae0c05f5bbb69b6e37e0119a')
    inspect('PiDoors-Mobile-unsigned.ipa')
    print('Employee release marker checks passed. Human inspection still required.')
