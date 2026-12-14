# M5.3 | PHP lifecycle simulation

Stacked on the [M5.2 review](../m52/REVIEW.md) in #13. Only files in this directory belong to M5.3. No autoload, web routes, UI, production SQL migration, real credentials, BLE adapter, device control, outbound API or cloud identity provider. Do not deploy or serve the review directory.

## Reproduce locally

From the repository root in a disposable, unprivileged checkout, use an isolated Windows account with Python 3.13, PHP 8.4 CLI including PDO MySQL, and a portable MariaDB 11.8 installation. No pip, npm or Composer install.

```powershell
python -B review/m53/run.py C:\lab\mariadb-11.8.5-winx64\bin C:\lab\php84\php.exe
```

The launcher only takes executable paths. It creates a new temporary datadir, applies the repository users table and migration plus the M5.2 lab schema and fictional rows via networkless bootstrap, and starts a separate temporary MariaDB process on a random IPv4 loopback port. Two real sessions are necessary for races. The server uses --no-defaults. A local grants initializer uses fresh random values, and workers check the fixture nonce before accepting commands. The PHP account has limited panel reads, physical card reads, append and read on events/operations, and insert/update/read on four lab tables. No physical table mutation or audit edits. The process and temporary tree are discarded on normal completion, including test failures. Do not run on shared machines. A hard interruption may require operator cleanup of the temporary process and fixture files.

## Implementation boundaries

[Simulation.php](Simulation.php) provides the CLI-only transaction service. [worker.php](worker.php) accepts one synthetic job from the harness after the session barrier. [scenarios.py](scenarios.py) is the executable example. None of the test actor tuples, clock, flags or fixture strings are trusted input formats for an HTTP handler.

| Command | Effect |
| --- | --- |
| create, deactivate, reactivate | Create fictional employee, disable mobile participation and retire outstanding records, or allow fresh enrollment only |
| invite, cancel, expireInvite | One pending invitation per owner. Check simulated personnel verification and server-time deadline. |
| accept | Verify fixture owner, synthetic identity and binding assertions and fictional invitation value. Consume once and create a unique device in one transaction. |
| issue, suspend, reinstate, expire, revoke | Change synthetic lifecycle records using revision checks. An active row alone never grants access. |
| lose | Revoke only that device and its live issuances. Other devices and all physical cards stay untouched. |
| reissue | Insert a successor on a bound same-owner device. Require a terminal source. Keep the source unchanged and never copy policy. |

Only the test harness supplies system expiry actions. Times use a deterministic UTC fixture clock, independent of workstation time. No background scheduler. Use one employee row as a serialization point. Panel commands first lock and recheck the panel row. This coarse panel lock favors integrity over throughput in a small lab.

For each accepted mutation, store the canonical flat command digest and historical result under actor and request key. Insert one correlated event per changed subject revision. Commit all together or roll back. Recheck authority before replay. An identical retry returns its original receipt. Supplied clock and fault injection are test controls outside the command digest. Each PHP process exits after one job, so matching across processes exercises persisted receipts. It does not simulate a database crash.

## Independent checks

Run [M5.2 regression instructions](../m52/README.md) separately. The M5.3 launcher exercises ten scenario groups with fresh MariaDB data per launch.

1. Verify MariaDB rejects UPDATE and DELETE on operations, events and physical cards.
2. Reject invalid roles, owner mismatches, incomplete proofs, duplicate pending invitations and expiry at the exact deadline.
3. Inject a duplicate audit revision after a successful insert and verify the pre-command snapshot is intact.
4. Release two sessions with different keys on a pending invitation. Expect one winner, one stale command and one new binding with two events.
5. Race same-key commands and reopen PHP sessions. Verify identical receipts and conflicts on changed input.
6. Check individual suspension/reinstatement, stale revision, terminal source, wrong-owner destination and successor uniqueness.
7. Revoke a lost device, check sibling isolation, then enroll a replacement and reissue.
8. Exercise explicit issuance, cancellation, expiry and an early expiry rejection.
9. Disable and re-enable an employee. Verify no restoration of old state, no replay while disabled and unchanged physical records.
10. Race acceptance with deactivation. Either serial order must end disabled with no bound device. Compare correlation sets.

## Remaining gates

The fixture database and HTTP contract are deliberately separate. UI and API integration, full input validation, attestation, production identity proof, secure key management, TLS, rate limiting, keyed fingerprints for sensitive commands, request retention, real-time expiry processing, deadlock retries, and audit protection against privileged operators remain open. No actual access decisions, legacy policy invalidation hooks, directory integration or propagation were implemented. Mobile enforcement must stay disabled until those dependencies are independently reviewed. Existing physical access can remain valid after employee deactivation. Offboarding must review physical cards separately.

The Windows run does not establish Debian 13 compatibility, full availability under contention, privileged tamper resistance or production readiness. Rehearse the [Debian recovery gates](../m52/REVIEW.md) first. Licensing clarification is mandatory before derivative integration or distribution. No release, merge or deployment approval is implied.
