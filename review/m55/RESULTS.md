# M5.5 test results

## Executed

- Existing panel in Edge and employee React Native components rendered through React Native Web in a separate 390 x 844 browser context. The portal created Fictional Indigo and an invitation. The private launcher paired the employee. The employee accepted and saw Awaiting issuance. The administrator issued, suspended, reinstated and revoked. Explicit status refresh showed the same synthetic ID at revisions 1, 2, 3 and 4. No admin controls appeared in the employee screens. This is a browser result, not an iPhone installation.
- Windows x64 with MariaDB 11.8.5, PHP 8.4.28 and Python 3.13.5. Employee API scenarios passed including isolation from other invitations, forged-input rejection, duplicate acceptance, deactivation and profile rotation. All 10 concurrent/lifecycle scenario groups passed. Employee TypeScript, three transport unit tests and the browser bundle passed with Node 22.24.0. The Node TypeScript loader reported its module format warning. No native build.
- Synthetic Node HTTPS tests with OpenSSL 3.5.10 passed for matching trust and identity, rejected an unknown issuer and a mismatched IP SAN. The latter two delivered zero application requests. No browser or OS trust overrides. No physical phone, platform trust store, networked gateway or external system was tested.
- [M5.4 addendum](../m54/VALIDATION.md) records the successful committed-response retry, UI regression with a mock physical API and separate extracted PHP/MariaDB regression. Physical card creation without a first scan remains incompatible with the legacy NOT NULL schema. Both variants passed CRUD in the nullable exercise. Legacy code and installed database schemas were not modified.
- The complete M5.4 rehearsal passed on an offline QEMU guest with the Debian 13.8 package set, Debian cloud kernel 6.12.117, 2 GiB RAM and no network adapter. This included migration rerun, partial migration resume, interrupted audit transaction rollback, cold restore, concurrency and 53 HTTP response checks. The expanded M5.5 exercise used separate passes. The initial reduced guest omitted a PHP include for the added physical probe. With that restored, a later temporary instance hit a startup timeout after the baseline suites passed. The lab-only startup polling budget was increased from 150 to 600 attempts. The physical and employee probes then completed together in a fresh guest. No claim of a single uninterrupted combined M5.5 run. MariaDB logged address discovery warnings on the guest without a network interface.

## Final targeted Debian console extract

```
PRETTY_NAME="Debian GNU/Linux 13 (trixie)"
Python 3.13.5
PHP 8.4.27 (cli) (built: Oct 21 2026 07:53:46) (NTS)
mariadbd  Ver 11.8.9-MariaDB-0+deb13u1 from Debian for debian-linux-gnu on x86_64 (-- Please help get to 10k stars at https://github.com/MariaDB/Server)
BASE LIMIT: unscanned insert rejected (1048) on NOT NULL schema
PASS unscanned PHP create/update/delete in temporary tables
PASS scanned PHP create/update/delete in temporary tables
PASS scoped profile, wrong invitation, forbidden input, no panel access
PASS create, invite, accept, duplicate acceptance and server issuance
PASS suspension, reinstatement, revocation with server revisions
PASS disabled owner and rotated synthetic profile isolation
M55_RESULT=0
[   75.218171] reboot: Power down
```

The database error 1048 is a known compatibility result, not permission to alter legacy data. The PHP route probe uses temporary tables, stubbed helpers and no controller synchronization. There was no production CSV, physical card reader or live HTTP handler test.
