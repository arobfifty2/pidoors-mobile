# M5.4 | Cards administration lab

Draft stacked on #14. [HTTP router](router.php) · [disposable test launcher](lab.py) · [React extension](../../pidoors-ui/src/pages/MobileLab.tsx) · [lifecycle service](../m53/Simulation.php). Review only. Keep the lab out of deployments.

## Scope and authority

The existing Cards route, sidebar, admin guard, theme provider, React Query and CSRF client are reused. Vite mode `m54` alone loads the mobile component. Regular web builds retain the physical UI. The lab has a separate PHP development router with a private empty document root, an explicit static asset allowlist and fictional physical reads. No API proxy, panel login, real invite delivery, employee acceptance endpoint or production controller routes. Existing physical edit and CSV tools remain part of the original page. The preview declines unsupported requests and physical writes. Other administration pages have no lab data source.

The CLI launcher creates random sessions for fictional panel accounts in a private temporary directory. The interactive launch uses a one-use local ticket and a same-site HTTP-only cookie. No client can select a principal, inject fixture proofs, choose server time, or trigger fault injection via a command body. The lab router checks Host, POST Origin, session, active panel administrator and CSRF. The service locks and rechecks panel status before mutations and receipt replay. No production authentication. Loopback HTTP is restricted to this synthetic exercise. Use a disposable single-user VM, never a shared server. The test clock is fixed at 2030-01-01 UTC.

## Versioned administrative contract

Prefix `/api/v1/admin/`. GET employees returns the fictional employee, device, credential, invitation and recent event projection, including active physical card counts. All mutations are POST with an allowlisted JSON object, reasonCode from the per-operation list in Simulation::REASONS, Idempotency-Key and X-CSRF-Token. Supply If-Match with a quoted positive revision for existing subjects. IDs are internal lab integers. No mass assignment.

| Relative path | Additional input |
| --- | --- |
| employees | label starting with Fictional |
| employees/{id}/deactivate or reactivate | none |
| employees/{id}/enrollments | expiresAt in UTC, e.g. 2030-07-01T00:00:00Z |
| enrollments/{id}/cancel | none |
| devices/{id}/credentials | expiresAt |
| devices/{id}/revoke | none |
| credentials/{id}/suspend, reinstate or revoke | none |
| credentials/{id}/reissue | expiresAt, deviceId and deviceRevision, with source credential If-Match |

Exact retries by a currently authorized administrator return a historical receipt even if the employee was subsequently disabled. New commands on disabled employees are blocked except reactivation. Inactive administrators and disabled employee sessions cannot retrieve those receipts. A changed valid payload conflicts under the original key. Administrative reasons propagate to every dependent event in the transaction. Reissue locks and validates both revisions and inserts a separate successor. A receipt says what happened at commit. Refresh GET for current lifecycle state. Neither is access authorization. Mobile enforcement is always false.

## Windows reproduction

Use a clean disposable checkout, Python 3.13, PHP 8.4 CLI with PDO MySQL, MariaDB 11.8 portable and Node 22 with npm. From the repository root in PowerShell, adjust only local executable paths.

```powershell
$db = 'C:\lab\mariadb-11.8.5-winx64\bin'
$php = 'C:\lab\php84\php.exe'
python -B review/m52/test_contract.py
& $php -n review/m52/legacy.php
python -B review/m52/lab.py $db
python -B review/m53/run.py $db $php
python -B review/m54/lab.py $db $php
Push-Location pidoors-ui
npm ci --ignore-scripts --no-audit --no-fund
npx --no-install tsc --noEmit
npx --no-install vite build --mode m54 --outDir dist-m54
Pop-Location
python -B review/m54/lab.py $db $php --preview
```

Use only the printed loopback /lab URL and paste the single-use ticket into that local form. Keep it private. Stop with Ctrl+C to discard this run. If interrupted abnormally, verify temporary processes and data are removed. Never use Vite's normal proxy to exercise this lab.

1. Open Cards. Confirm the two fictional physical records and switch themes.
2. Under Mobile credentials select Fictional Avery. Review the active physical card warning. Suspend, reinstate and revoke credential 61, then replace onto device 53. Confirm a distinct successor and a retained retired row.
3. Issue on the available device. Revoke one device and check that its sibling is unaffected.
4. In Enrollment invite and cancel. Add a fictional employee. A separate CLI fixture has already accepted invitation 43 so that device management can be tested. New invitations remain pending until canceled. There is no simulated employee verification control in the browser.
5. Deactivate Avery. Verify the physical warning and retired records. Reactivate and check that no old device returns. Check a narrow viewport. Reload for the current snapshot, then stop the lab.

## Debian 13 recovery rehearsal ([executed in QEMU](VALIDATION.md))

Prepare an isolated Debian 13 VM with no route to production. Use an unprivileged account, fresh snapshot, preinstalled MariaDB server tools, PHP CLI with pdo_mysql, Python 3 and Bash. Keep packaged database services stopped. Verify OS and package versions, storage, datadir permissions, available loopback and native table name case. No site configuration, data or secrets. Run from the repository root:

```bash
M54_DISPOSABLE=YES bash review/m54/debian13.sh
```

The script rejects root and other OS versions. It connects no external data source. The [M5.2 recovery runner](../m52/lab.py) applies the pinned baseline in a fresh temporary directory, tests empty and populated states, reruns additive DDL, interrupts between tables, restores a stopped cold copy into a different directory and checks the physical facts and absence of draft tables. Then M5.3 and M5.4 use independent new fixtures. Record all exit codes, actual engine versions and any Debian package path, plugin, authentication or case differences. Stop on mismatch, preserve sanitized diagnostics and revert the disposable VM. No restore over any existing database. Follow the [broader recovery review](../m52/REVIEW.md) before any later migration. The test does not verify disaster recovery of a production ledger.

## Evidence and limits

See [follow-up results and known physical card limitation](VALIDATION.md). Windows x64 tests passed with MariaDB 11.8.5, PHP 8.4.28, Python 3.13.5, Node 22.24.0. 12 MariaDB checkpoints, 11 Python checks, 8 PHP helper cases, 10 lifecycle scenario groups and 53 HTTP responses. Browser exercise used the current SPA in headless Edge with 11 simulated changes, both themes, 390px and desktop layouts. Both portal modes built. The default JS had no MobileLab chunk or mobile API markers. Vite reported its large chunk warning.

The lab uses a single-worker HTTP server. Concurrent PHP sessions are tested separately via the M5.3 harness. No production permission evaluation, real device identity, live physical regressions, external directory sync, scale or end-to-end employee onboarding. No native mobile build. Independent security approval and license clarification remain gates before integration or distribution.
