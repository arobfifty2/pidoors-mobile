# M5.7 · Isolated employee iPhone lab

Draft on #17 at ffa4c7420ae294de67ed81c7a77d218d974f2e58. This guide supersedes the M5.6 example gateway for this rehearsal. No network deployment or native build has been authorized.

## Smallest homelab

Use one disposable Windows VM on the existing homelab with a snapshot, 2 vCPU, 4 GB RAM and 20 GB free as a starting estimate. Use its desktop for the administrator. Use a private test SSID/VLAN with no production, controller or WAN route during testing. Stage dependencies first. Reserve two addresses, for example 192.168.57.10 for the VM and 192.168.57.20 for the phone. In isolated DNS only, point employee.pidoors.test to the VM. Permit only the phone to TCP 8443 on that VM. No port forwarding. Keep the original server, database, DNS and Pi offline from this segment.

    iPhone → HTTPS employee.pidoors.test:8443 → VM Node gateway → loopback employee PHP
    VM browser → separate loopback Cards portal → administrator PHP
    Both PHP listeners → one disposable synthetic MariaDB fixture

The gateway binds only the supplied private IP, checks the phone IP and Host, rejects browser origins, cookies, bodies and other routes, and forwards only the synthetic bearer to the loopback employee port. GET state and POST numeric invitation acceptance only. TLS 1.2 minimum. No upstream Location, cookies or redirect forwarding. No request logging. IP filtering is supplementary. Profiles are short-lived lab capabilities with no production identity or device assurance.

### First run without a phone

Use the [M5.5 setup](../m55/README.md) and [M5.6 web preparation](../m56/README.md) from a clean checkout. Verified local tools were Python 3.13, portable MariaDB 11.8.5, PHP 8.4 with PDO MySQL, Node 22.24.0, npm 10.9.9 and OpenSSL 3.5.10. Put node and openssl on PATH. Set $db to the portable bin directory and $php to php.exe. From the checkout root in PowerShell:

    python -B review/m57/rehearse.py $db $php
    Push-Location prototypes/mobile-employee
    npm test
    node --experimental-strip-types tls.test.mjs
    Pop-Location
    Push-Location prototypes/mobile-diagnostic
    npm run typecheck
    node scripts/employee.cjs
    node --experimental-strip-types --test tests/*.test.mjs
    Push-Location scripts
    python -B -m unittest
    Pop-Location
    Pop-Location
    node review/m56/preview.cjs

The rehearsal creates temporary certificates and binds only loopback. Its issuer is trusted only by the test client. Never use these keys on a phone.

### Later approved device exercise

1. Use a dedicated lab CA outside the checkout and VM, never the PiDoors CA. Issue a short-lived SHA-256 RSA 2048+ server certificate for DNS SAN employee.pidoors.test with serverAuth, CA false, digitalSignature and keyEncipherment. Require critical CA constraints and keyCertSign on the CA. Keep the CA private key offline. Put only the leaf key and full server chain under restricted VM permissions outside the project. Confirm clock, chain, dates and DNS identity. See [Apple requirements](https://support.apple.com/en-us/103769).
2. Prefer a spare iPhone. A manually trusted root affects the whole phone. Verify the public lab root fingerprint out of band before installation. Follow [Apple trust guidance](https://support.apple.com/en-ie/102390) for the dedicated root only. Remove the profile and trust afterward. If device-wide lab trust is unacceptable, stop and review a separate trusted hostname and certificate plan.
3. Run the preview, take the employee port only from its printed employee URL, and start the gateway in a second terminal. Substitute the actual private addresses, isolated paths and port. Never enter the administrator port. Stop and restart the gateway for every fixture restart.

       python -B review/m56/lab.py $db $php --preview
       node review/m57/gateway.mjs 192.168.57.10 192.168.57.20 50123 C:\LabTLS\chain.pem C:\LabTLS\leaf.key

4. Check the leaf locally with the following command. Use -untrusted intermediates.pem for a delegated issuer. From the phone, the HTTPS root should return a refusal with no certificate warning. Do not bypass warnings.

       openssl verify -x509_strict -purpose sslserver -verify_hostname employee.pidoors.test -CAfile root.pem leaf.pem

5. After separate build and installation approval, allow local networking only for PiDoors Lab. With dummy input first, test an unrelated issuer, wrong DNS SAN and expired leaf one at a time on the disposable gateway. Require no completed HTTP request. Restore the correct chain. In a dedicated redirect fixture returning 307 with a local counting sink, require zero follow-ups. Never redirect to an external site. Stop if any negative check fails. The Node regression covers these cases locally. Native behavior remains unverified.
6. Open the loopback portal on the VM and follow the [M5.6 walkthrough](../m56/README.md). Use only Fictional Indigo. The private profile is entered on the phone at runtime. Never put it in a URL, repository, workflow input or screenshot. Verify issuance, suspension, reinstatement and revocation after refresh. Test the four tabs, themes, Settings and absence of administrative actions. Leave radio tests mocked.
7. Background the app during a refresh. Change status on the VM. Resume and require a new fetch. No late response may restore an old profile. Interrupt the gateway and refresh. Require Stale on failure, backgrounding or age 30 seconds. At 120 seconds discard cached data and observations. Recover via refresh. Foreground polling is every 15 seconds. No offline authorization. Leave profile, stop gateway with Ctrl+C, quit fixture with q, remove trust and local DNS mapping and revert the VM.

## Build review and hold points

[Workflow](../../.github/workflows/ios-lab.yml) restored from #12, run 49199638292. Original workflow SHA-256 9045f20defda125556f1703e4087b0fed690cc29c3cdc5ea6a60468e06271082. Packaging and provenance share one file. The incident-only workflow is unrelated. No triggers except manual dispatch. Read-only contents, pinned actions, macos-26-intel 45 minutes and Ubuntu 25 minutes, one-day IPA and 14-day evidence retention unchanged. Check Actions budget and availability separately before approval.

- After explicit approval only, review the branch tip, select Actions → iOS lab IPA → Run workflow → review/m57-iphone-lab. Verify the exact reviewed SHA before confirming usage. The default branch version has a different guard. Never run against main. Use Xcode 26.6 17F113, CocoaPods 1.17.0 and the original Node/npm versions. Record any runner/SDK drift. Build unsigned Release ARM64 with embedded JS. Never supply signing keys or Apple credentials to CI.
- Fixed public origin https://employee.pidoors.test:8443, dotenv disabled. expo/fetch implements the explicit redirect error path in NativeResponse.swift. The default RN iOS handler follows redirects. Web preview retains browser fetch. No new mobile package. Android native behavior is untested.
- iOS identifier com.arobfifty2.pidoors.employeelab, display name PiDoors Lab and separate scheme/slug. Retain internal PiDoorsSim executable for provenance. Preserve installed M4. Before sideloading verify the final signed identifier differs from installed M4 even if the signer rewrites it. No Android identifier change.
- Native source graph, connected tests, app identity, permission purpose, bundle markers, secret patterns and lock digest are checked before upload. Source screening cannot certify an unbuilt bundle. Inspect the actual JS, native contents, plist, URL schemes, entitlements and signing changes independently. Any secret, unexpected permission or simulation control means HOLD.
- Linux runs original inspector tests at 97d5bd97503f990d93abd55a978e0f6fe88ece7f then applies [the reviewed identity patch](../../prototypes/mobile-diagnostic/scripts/employee.patch) and reruns them. Only the new identifier and exact local-network description are accepted. No blanket permission exemption. ZIP and IPA checks, fresh ClamAV and complete explicit OK coverage remain mandatory. Eight independent digest counts supplement path checks. Known Expo flags can still produce HOLD. Review every finding, never suppress failures or browser warnings.
- Verify delivered evidence hashes and retained Podfile.lock, SBOM, npm/pods and framework identities against 49199638292. Expect application and JS changes. Require review for any native or toolchain drift. No installation without recorded independent review. Licensing remains a distribution and integration gate.

## Results before native approval

40 mobile and 3 legacy client tests passed. TypeScript and 11-file employee graph passed. Web bundles separated. 12 provenance/release tests, 12 original inspector tests and 13 employee inspector tests passed with fixtures. YAML parsed locally. No CI execution. Six Node HTTPS scenarios passed including rejected issuer, name, expiry, redirect and gateway restrictions. Python strict TLS through the gateway to disposable MariaDB/PHP passed enrollment, duplicate acceptance, issuance, suspension, reinstatement, revocation, disabled owner and profile rotation.

Seven retained evidence checksums verified. All 515 npm records including SHA-512 integrity matched. Package lock SHA-256 f54f1067b063833f8767832e58aa65f30f2c887dae0c05f5bbb69b6e37e0119a. M4 had 177 pod entries and eight native frameworks. No new binary, scanner verdict, native TLS result, LAN test, hardware operation or physical Cards regression is claimed.
