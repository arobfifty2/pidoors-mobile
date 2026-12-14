# M5.5 | Employee enrollment lab

Stacked on the revised [M5.4 lab](../m54/VALIDATION.md). Two independent interfaces use the same disposable MariaDB fixture. The administration portal runs the existing Cards page in m54 mode. The [employee app](../../prototypes/mobile-employee/Employee.tsx) is a separate React Native / Expo entry with the navy and teal theme carried over from the M4 integration candidate at 4bf1683fde30ce2c25f0bbb70d156b6508385158. This branch has no dependency on an unmerged mobile PR. The M4 simulation, development controls and BLE diagnostics remain on their original branch. They are absent from this entry and the employee dependency manifest.

## Trust boundaries

1. An authorized fictional panel operator creates an employee and invitation via the existing M5.4 administration API. Its receipt is historical only. An invitation is not an issuance.
2. A local operator using [lab.py](lab.py) selects the employee number out of band. The [CLI provider](pair.php) checks that an enabled fictional employee has a pending invitation, reconstructs the synthetic invitation proof from the correlated operation and verifies the stored digest. No real email, directory or phone identity is involved.
3. One active lab profile at a time. The temporary 30-minute bearer represents an independently verified person and device **only in simulation**. The profile file stores a digest, scoped IDs, revision and the synthetic proof outside the document root. A replacement profile invalidates the previous one. The app holds the bearer in memory. Do not share console output. Leaving the profile clears local state but does not revoke the server-side profile until rotation, expiry or teardown.
4. The [employee listener](employee.php) has exactly two API operations. GET /api/v1/me/state returns the scoped invitation, bound device and latest relevant credential. POST /api/v1/me/enrollments/{id}/accept takes no body. It checks the server-owned profile and reuses the transactional M5.3 accept command. Stable operation keys make retries idempotent. It returns a fresh snapshot even on replay. Callers cannot choose the actor, employee, proof, clock, state or device. The employee listener does not serve panel routes.
5. Only the panel issues and changes credentials. The app displays the server revision and lifecycle state, refreshes explicitly, when active at 15-second intervals and on foreground, and removes the displayed credential on a failed refresh. Displayed state may lag while a request is in flight or the app is backgrounded. No policy assignment, offline authorization, reader communication or door action is implemented. Every successful snapshot must declare enforcement false.

## Run from the repository root

Use a disposable single-user workstation or VM. On Windows the verified toolchain was Python 3.13.5, MariaDB 11.8.5 portable, PHP 8.4.28 with PDO MySQL, Node 22.24.0 and npm 10.9.9. OpenSSL 3 is required only for the additional TLS transport tests. Supply local executable paths, never a DSN. Use an isolated temporary location. No live server configuration is consumed.

```powershell
$db = 'C:\lab\mariadb-11.8.5-winx64\bin'
$php = 'C:\lab\php84\php.exe'
python -B review/m55/lab.py $db $php
Push-Location pidoors-ui
npm ci --ignore-scripts --no-audit --no-fund
npx --no-install tsc --noEmit
npx --no-install vite build --mode m54 --outDir dist-m54
Pop-Location
Push-Location prototypes/mobile-employee
npm ci --ignore-scripts --no-audit --no-fund
npm run typecheck
npm test
node --experimental-strip-types tls.test.mjs
npm run preview
Pop-Location
python -B review/m55/lab.py $db $php --preview
```

The two web compilation steps are local previews. No Xcode, Android, native build or CI dispatch. Both listeners are restricted to IPv4 loopback, with only ephemeral database data. No normal Vite development proxy. Close the lab with q at the prompt or Ctrl+C. If interrupted abnormally, check for remaining temporary processes and fixture files.

### Manual walkthrough

1. Open the printed administrator /lab URL and paste its one-use ticket. Open the employee URL in a **different browser profile**. Do not put either value in a URL or screenshot.
2. In Cards → Enrollment choose Add employee, enter Indigo and confirm. Select Fictional Indigo from the employee menu. Choose Invite employee and confirm. In a fresh run this employee is number 3.
3. Enter that employee number at the local console prompt. Paste the returned temporary profile into the employee screen. Select View invitation, verify the fictional name and choose Accept invitation. Expect Awaiting issuance. No administration control is needed on the phone.
4. Refresh the administrator page, open Mobile credentials and reselect Fictional Indigo. Select Issue credential beside the new device and confirm. Choose Refresh status in the employee view. Expect Active, revision 1.
5. Suspend, reinstate and revoke in the portal. Refresh the employee view after each action. Expect Suspended, Active, Revoked at revisions 2, 3 and 4, with the same credential ID. A revoked row remains retired.
6. Review physical cards separately on offboarding. The legacy NOT NULL limitation and isolated physical regression coverage are documented in [M5.4 validation](../m54/VALIDATION.md).

### Automation

The default lab.py mode runs HTTP checks without a web build. For the [two-context browser test](browser.cjs), provide an existing playwright-core installation resolvable by Node (for example via NODE_PATH), M54_EDGE pointing to a supported local Chromium executable, and both compiled web previews. Run the same launcher with --browser instead of --preview from a private, empty output folder using absolute paths. It saves eight PNGs. Automation expects the first new employee in fresh data and uses separate browser contexts. Cross-origin network requests are blocked by the test harness.

## Network and release gates

**Local preview only.** HTTP is confined to loopback in the desktop web exercise. The native entry reads a fixed EXPO_PUBLIC_LAB_ORIGIN and refuses cleartext. No host override is available on the phone. No listener is exposed to LAN devices. A later approved network test requires an isolated HTTPS gateway for the employee API only, a trusted CA and a valid matching hostname or IP SAN. Verify actual platform rejection of wrong identity, missing trust, redirects and expired certificates before sending a profile. Do not expose the development servers or disable certificate verification. The Node TLS test uses ephemeral certificates and child-scoped trust. It is not evidence of native platform TLS behavior.

Test-only bearer handling and fixture-derived proof do not provide production identity assurance. There is no real device attestation, native secure storage, employee MFA, enrollment delivery or production authentication. The listeners share the disposable lab database account. Separate least-privilege runtime identities and independent security review are required before real integration. Licensing and distribution clarification remain explicit gates. No authorization to merge, deploy or initiate native builds is implied.

## Debian 13 rehearsal

For an independent rerun, provision a disposable Debian 13 amd64 VM with 2 vCPUs, 4 GiB RAM and 16 GiB disk. Use an unprivileged account with MariaDB server tools, PHP CLI with pdo_mysql, Python 3 and Bash already installed. No production secrets or databases. Stop packaged services, detach external network interfaces, leave loopback available and snapshot the guest. From the repository root:

```bash
M54_DISPOSABLE=YES bash review/m55/debian13.sh
```

The guard name is inherited from M5.4. Each exercise uses a separate temporary datadir. Record exit codes and verify the restore checkpoint before discarding the guest. Follow [M5.2 recovery controls](../m52/REVIEW.md) before any later production proposal. A cold restore in a disposable directory does not validate production backup retention or rollback of a populated live ledger.

See [validation notes](RESULTS.md) for executed scope and limitations.
