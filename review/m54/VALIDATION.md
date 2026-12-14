# Review addendum before M5.5

The replacement dialog freezes the serialized command once. A disabled fieldset is never read on retry. The browser regression sends the first POST through to the real lab, discards its committed response, confirms the selector is disabled, retries and checks exact body, nonempty Idempotency-Key, If-Match, equal receipts and just one successor. Passed in Edge against temporary Windows MariaDB. To repeat, use the M5.4 preview with a fresh ticket. Run retry.cjs with Node and playwright-core resolvable, M54_EDGE set to the local Edge executable, and feed a JSON object on stdin with host (127.0.0.1:port) and ticket. Use a private temporary directory for screenshots. Never save or publish the ticket.

## Physical compatibility

Existing physical Cards component and production PHP route bodies are preserved. The browser test covers the real React form, search, creation, edit of an unscanned id:<pk> and deletion of a scanned ID with intercepted fixture responses. The separate physical.py test uses physical.php to execute actual reviewed PHP card mutation blocks with isolated temporary tables on local MariaDB. Authorization, logging and controller synchronization are stubbed in that probe. Temporary-table privilege is enabled only for this separate exercise. From the repo root run python -B review/m54/physical.py with the same two executable arguments as lab.py.

**Existing compatibility issue** — the pristine database_migration.sql cards.card_id column is NOT NULL. The existing POST route intentionally inserts NULL before a first scan. The strict base case returned MariaDB error 1048. With only the temporary table changed to nullable, scanned and unscanned create/edit/delete passed. Do not assume a site's installed nullability. No production change is included. No combined live PHP/browser, CSV round-trip or reader validation was performed.

## Debian 13 result

Executed review/m54/debian13.sh as uid 1000 in a disposable offline QEMU x86_64 guest using an index-checked Debian 13 package set and matching cloud kernel, 2 GiB RAM, emulated CPU, RAM-backed filesystem, no network adapter, host mounts or persistent disk. The guest used loopback for worker sessions. The first minimal image lacked libacl for sed. After supplying the runtime dependencies, the entire script returned zero and the guest powered down. This exercises the migration and cold recovery procedure, not a full systemd installation, an in-place server upgrade, a distribution package upgrade or disaster recovery of a live ledger. For a conventional repeat use a disposable Debian 13 amd64 VM, 2 vCPUs, 4 GiB RAM and 16 GiB disk with the tools in README.md. Keep services stopped and run unprivileged. The browser and temporary PHP route probe ran separately on Windows.

Sanitized serial summary

```
PRETTY_NAME="Debian GNU/Linux 13 (trixie)"
Python 3.13.5
PHP 8.4.27 (cli) (built: Oct 21 2026 07:53:46) (NTS)
mariadbd  Ver 11.8.9-MariaDB-0+deb13u1 from Debian for debian-linux-gnu on x86_64 (-- Please help get to 10k stars at https://github.com/MariaDB/Server)
Ran 11 tests in 1.995s
OK
PASS 6 panel/CSRF cases and 2 card address forms
OK
PASS fresh schema without fixture rows
PASS 0.4.11 migration and populated physical baseline
PASS additive migration and populated rerun
PASS rejected duplicate pending
PASS rejected duplicate acceptance
PASS rejected wrong employee
PASS rejected duplicate active
PASS rejected orphan permission
PASS lifecycle isolation, rollback and legacy administration
PASS failed audit insert leaves no mutation after disconnect
PASS cold restore into separate directory
PASS partial DDL resume and nullable-card variant
OK
PASS physical and audit write restrictions
PASS role, ownership, bootstrap and deadline denials
PASS second audit failure rolls back enrollment, device, ledger and first event
PASS competing keys consume once with two correlated events
PASS durable replay across PHP processes, key conflicts and identical-key race
PASS individual revocation, suspension, terminal source and unique successor
PASS lost-device isolation, new enrollment and replacement
PASS issuance, expiration boundary and invitation cancellation
PASS employee off/on, no resurrection, physical cards unchanged
PASS acceptance versus deactivation serializes to disabled
OK
PASS administrator checks, CSRF, strict command input and physical isolation
PASS revision guard, lifecycle, historical receipt and successor-only reissue
PASS device loss, issuance, employee, invitation and cancellation
PASS correlated reasons, offboarding, authorized replay and logout (53 HTTP responses)
M54_RESULT=0
[   98.326425] reboot: Power down
```
