# M5.6 · Employee lab in the M4 shell

Stacked on #16. The first commit imports only prototypes/mobile-diagnostic from #12 at 4bf1683fde30ce2c25f0bbb70d156b6508385158. Use this guide in place of the original simulator startup notes. No workflow import. No production integration.

## Boundaries

The default index.ts loads EmployeeApp. Connected reuses the M4 Frame, pass, tabs, interaction styles and themes. Settings opens the original diagnostics with its own session. The shared M5.5 client has only read state and accept invitation. The legacy prototype re-exports it. All employee data and up to 20 observed changes live in memory. Activity is incomplete by design and cannot show actual access or authoritative audit history.

The employee entry never imports the simulation UI. To work on Simulation Lab only, in a separate disposable development copy set package main to development.ts locally and use a development client. That entry rejects release mode. Never commit that selection or package that tree. Review the native dependency graph and release bundle again before installing. No status is permission to open a door.

Foreground polls every 15 seconds. Refresh manually after an administrator action. Current means a confirmed snapshot under 30 seconds old. Backgrounding, transport failure or age marks it stale. At 120 seconds or clock reversal discard cached status and observations. A rejected profile or leave clears the session. A pending acceptance with uncertain delivery requires checking the refreshed state. The server controls the lifecycle. There is no offline credential.

## Repeatable review

Follow [M5.5 setup](../m55/README.md) for disposable MariaDB, PHP, Python, Node, OpenSSL, both npm installs and the m54 portal web compilation. From the repository root in PowerShell, with $db and $php set as there:

    Push-Location prototypes/mobile-diagnostic
    npm ci --ignore-scripts --no-audit --no-fund
    npm run typecheck
    node --experimental-strip-types --test tests/*.test.mjs
    Pop-Location
    Push-Location prototypes/mobile-employee
    npm run typecheck
    npm test
    node --experimental-strip-types tls.test.mjs
    Pop-Location
    node review/m56/preview.cjs
    python -B review/m56/lab.py $db $php --preview

Use separate browser profiles for the printed URLs. Enter the one-use ticket only in the admin portal. Cards → Enrollment → Add employee → Indigo → Confirm. Select Fictional Indigo and invite. Enter its number at the console, then enter the temporary profile on Home → View invitation → Accept invitation. Issue from Cards. Refresh the phone after issuance, suspension, reinstatement and revocation. Check Credential and Activity. Interrupt only employee requests to see Stale. Restore connectivity and refresh. Check Settings, dark theme, diagnostics and Leave profile. Stop with q. Never share tickets, profiles or private keys.

For automation substitute --browser and use the M5.5 Playwright prerequisites with an empty private output directory and absolute paths. The web renderer substitutes safe areas, vectors and BLE. It cannot demonstrate native rendering or radio behavior.

### Recorded local results

- TypeScript passed for both clients. 39/39 mobile tests including eight connected tests and 3/3 standalone client tests passed. Web graph separation checks passed.
- Two isolated Edge contexts passed enrollment through revocation, outage and recovery, navigation, theme, mock diagnostics and leave against disposable PHP/MariaDB. Node loopback HTTPS accepted trusted identity and rejected untrusted issuer and wrong IP.
- No administration portal, schema or physical Cards changes. Physical creation was not revalidated in this increment. See [CARDS-001](../../docs/known-issues/CARDS-001.md).

### Baseline and native test gates

M4 run 49199638292. Original mobile package manifest, lock and app config retained. Lock SHA-256 f54f1067b063833f8767832e58aa65f30f2c887dae0c05f5bbb69b6e37e0119a. All 515 npm records matched by name, version, dev/optional flags and SHA-512 multiset. No new mobile dependency. Prior evidence lists 177 pod entries across 108 roots and eight frameworks. No new native evidence exists.

1. Obtain separate approval for a disposable lab network and native build. Use an isolated test device. Review bundle identifier and signing collision with M4 before installing. Preserve the Intel macOS build process and independent evidence checks. Recompare resolved Podfile.lock, framework hashes, permissions, entitlements, source, bundle and workflow against M4. Hold any unexplained differences or browser warnings.
2. [Gateway example](employee.nginx.example) is untested and intentionally incomplete. On the disposable host only, map a dedicated DNS name to the private lab interface. Restrict inbound TLS to the test phone. Use a trusted full chain with matching SAN, serverAuth and valid dates. Replace the sample host in both places and the employee port from --preview. Validate gateway configuration before use. Never expose the portal, PHP listener or database. Stop the gateway before stopping the lab and recheck the port on each restart.
3. Set EXPO_PUBLIC_LAB_ORIGIN to the reviewed HTTPS origin without a trailing slash in the approved bundling environment. No secrets in that setting. Check the release bundle includes the intended origin and excludes the simulator. No trust exceptions, redirects, profile logging or cleartext fallback. Test native wrong-name, expired, untrusted chain and redirect refusal with dummy data first. React Native redirect behavior requires explicit device validation. Fail closed if any negative test fails.
4. Only then repeat the walkthrough with the phone, including local network permission, background/resume, profile expiry, radio isolation and an outage over two minutes. Remove lab trust material and the temporary app afterward. No native test, external gateway, build or deployment was performed here.

Fictional bearer profiles have no production identity proof or secure device binding. Licensing clarification and independent security review remain mandatory before integration or distribution.
