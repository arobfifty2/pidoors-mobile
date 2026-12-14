# M5.8 closeout · Functional acceptance recorded, formal closure pending

Baseline [4adbd281](https://github.com/arobfifty2/pidoors-mobile/commit/4adbd281082903d3dc723aeae61c7f1c43b39f9e) remains the deployed reference. Preserve the signed phone installation separately from the original unsigned artifact. This follow-up is uninstalled. No mobile, controller, validator, workflow, DDL or physical authorization change.

The operator reported 14/14 checks passed. These covered the existing portal, fictional employee creation, invitation generation, retrieval and acceptance, device registration, issuance and display, suspension, reinstatement, revocation, stale status and reconnection, ten persistent events and controller recovery. Revisions 1–4 tracked issue, suspend, reinstate and revoke. The intentional BLE testing stop ended with verified MariaDB TLS, cache sync and online status. No physical unlock was tested. These results do not establish acceptance of this follow-up.

## Review gates

- See [the run disposition](SECURITY-49226428923.md). Obtain actual scan evidence and dated independent approval. No automated clearance.
- Obtain the Web CA custodian's offline storage, separate passphrase custody and restore-test attestation. Confirm disposition of any prior working copies. Do not record secret material.
- Record the iPhone owner's explicit device-wide trust approval, device alias, iOS version, date, verified SHA-256 public root fingerprint, profile method, scope and removal plan. Success over HTTPS is insufficient proof. See [Apple trust guidance](https://support.apple.com/en-ie/102390).
- Record deployed file differences, public root, web chain and key paths, certificate expiry, renewal owner and last-good rollback pair. Preserve the independent database/controller issuer and PHP signing path. Track HTTP bootstrap and shared controller signing authority as separate hardening items.
- The [upstream license statement](https://github.com/sybethiesant/pidoors/blob/a877d70cea0890e5ccc0ec52279a699d9375c472/README.md#license) describes free use, modification and distribution. No standalone license was identified at the candidate root. Retain the project gate for written confirmation of scope, attribution, branding and asset rights, third-party notices and dependencies before further derivative integration or distribution. No inferred SPDX license or release authorization.
- Project and security owners must record acceptance of residual findings and approve closure independently. Friendly device names and broader cosmetic work are deferred. No M6 work here.

## Scoped change for an already-installed server

Use only the separate [targeted release procedure](DEPLOY.md) after approval. The review archive and original full installer are not targeted updates. Preserve the original installation archive, recovery files and independent server backup.

## Web certificate deployment and renewal

The operator reported replacing an incompatible Nginx leaf with a dedicated Web CA and RSA 3072-bit, SHA-256, 365-day server leaf. The existing IP and DNS SANs, critical CA:FALSE, digitalSignature, keyEncipherment and serverAuth are the renewal baseline. Strict chain, purpose and IP verification, TLS 1.3 and HTTP 200 were operator-reported. No live certificate was read here.

1. Keep root signing material encrypted offline. Maintain a separately secured recovery copy, verify recovery under custodian supervision and record expiry reminders at 60, 30 and 14 days. If key custody is uncertain, stop signing and escalate. Never submit private material to GitHub.
2. Back up the current Nginx site, matching chain and leaf key securely. Generate a new restricted leaf key and CSR on the web host. Send only the CSR to the authorized offline signer. Verify the SAN list, issuer lifetime and server profile. Return only the signed leaf and any intermediates. Authenticate the public root fingerprint separately.
3. For a directly signed leaf, use the checks below with reviewed absolute paths. Add -untrusted with the intermediates for delegated issuance. Require matching public-key hashes and successful checks for every supported DNS identity.

```bash
openssl x509 -in "$LEAF" -noout -dates -serial -ext subjectAltName
openssl x509 -in "$LEAF" -pubkey -noout | openssl pkey -pubin -outform DER | openssl dgst -sha256
openssl pkey -in "$KEY" -pubout -outform DER | openssl dgst -sha256
openssl verify -x509_strict -purpose sslserver -verify_ip "$WEB_IP" -CAfile "$WEB_CA" "$LEAF"
openssl verify -x509_strict -purpose sslserver -verify_hostname "$DNS_SAN" -CAfile "$WEB_CA" "$LEAF"
```

4. Stage a versioned leaf-first chain and protected matching key. Change both Nginx references together. Require nginx -t before systemctl reload nginx. Confirm the active fingerprint, strict verification, no redirects, expected protocol, HTTP 200, portal and phone connectivity. Run install.py verify with the explicit public Web CA. Leave database and controller certificates untouched.
5. On failure restore the previous trusted, unexpired pair and site references, test configuration, reload and repeat verification. The old incompatible leaf is not a trusted fallback. If no valid pair exists, hold mobile use pending corrected issuance. No TLS exceptions or changes to database trust.

## Test evidence · follow-up workstation review

- Normal React build and headless Edge test of its compiled output passed. Mocked browser requests exercised physical card creation, editing, deletion, search and key handling, plus employee labels, identical names, pagination, selection isolation and missing actor fallback. No production HTTP writes. Run node upgrade/m58/portal.cjs with playwright-core resolvable through NODE_PATH and M54_EDGE pointing to a local Chromium executable.
- MariaDB 11.8.5 passed lifecycle, authentication, CSRF, migration interruption and drift tests. The new history test paged two same-name owners through 25 interleaved records each, in descending event order. Seeded physical cards were unchanged. Run python -B upgrade/m58/maria.py with the local MariaDB bin directory and PHP executable.
- PHP memory regression and eight Python upgrade tests passed including role and bearer denial, unknown employee, cursor overflow, route data, simulated rollback and config preservation. Three Web CA groups passed using OpenSSL 3.5 and local TLS. Covered valid Web CA, both cross-root failures, IP mismatch, expired leaf, client-only EKU, redirect rejection and invalid trust files.
- Existing physical.php tests passed scanned and unscanned operations on the temporary compatible schema. The strict baseline still rejected the unscanned NULL insert with 1048 (CARDS-001). No physical feature or schema change.
- 43 mobile, three standalone client, six client TLS/gateway cases and 12 provenance/release tests passed. The 11-file employee graph remained isolated. No native build, new virus scan, live TLS probe, server install or hardware test.
