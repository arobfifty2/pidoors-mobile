# PiDoors consolidated roadmap · M5.8 acceptance revision

**Lab functionality accepted. Formal closure pending.** [Acceptance record](CLOSEOUT.md) and [M5.9 contract draft](../m59/CONTRACT.md). Status describes the stated scope only. Deployment does not mean merged, licensed for redistribution, or approved for physical mobile access.

## Baselines and changes of scope

Reconciled the available operator deployment plan (M58-in-place-upgrade.md, sections 1–6), earlier acceptance report, [Phase 2 roadmap](https://github.com/arobfifty2/pidoors-mobile/blob/c4c22248179d993a553ede71058782f40a7aabbe/docs/ROADMAP.md), [mobile milestones](../../prototypes/mobile-diagnostic/MILESTONES.md), [installation package](README.md) and the two operator reports. The private plan and reports remain outside Git. A separate earlier master document titled PiDoors Deployment Plan could not be verified. Confirm any additional requirements before final sign-off.

The early planning draft put portability before the phone decision. Reviewed Phase 2 moved React Native to M3 and portability to M4. Later mobile M4 and server M5 reused those numbers. Track deliverables independently. The original M5 controller contract remains open. Keep M6 independent review.

| Scope | Status | Evidence and remaining boundary |
|---|---|---|
| Existing platform and PR #1 | Completed for the lab | Original PHP, React, MariaDB, Nginx, physical workflows and controller retained. Strict CA migration, verified controller connection, registration and cache sync reported. No fleet rollout inferred |
| M0 governance, PR #3 | Partial | Synthetic boundary and architectural direction recorded. Rights and independent approval open |
| M1 BLE, PR #2 | Completed for proof of concept | 11 ARM32 tests, READY, HELLO/WORLD, PING/PONG, invalid input and reconnect reported. Diagnostics carry no credentials |
| M2 recovery | Partial | 60 s sample averaged 1.20% CPU and 19,429 KiB RSS with 128 KiB observed growth. Restart, teardown, repeated loss, timeout, soak and agreed resource limits still require evidence |
| M3 diagnostic, PRs #4–5 | Partial across platforms | Physical iPhone, Intel macOS ARM64 package, free signing and exchanges completed. Android hardware, signing refresh, permission and background reliability deferred independently |
| Phase 2 M4 portability | Deferred | Common vectors, second Linux target, ESP32-S3, commercial SDK rights and capability matrix remain open |
| Mobile M4.1–4.4, PRs #6, #9–10, #12 | Completed for simulation | Themed four-tab UI, isolated diagnostics, fictional enrollment and lifecycle. Integrated iPhone install and enrollment reported. Development controls excluded from employee path |
| M4 security and provenance, PRs #7–8, #11–12 | Partial | Inventories and independent comparisons established. Earlier Firefox-blocked artifact remains separate. Do not transfer prior scan results to M5.8 |
| Remaining mobile experiments | Deferred | Face ID evaluation, secure production storage, simulated dynamic decisions and decision history. Current lifecycle history proves no door decisions |
| M5.1–5.4, PRs #13–15 | Completed for synthetic scope | [Contracts](../../review/m52/API.md), employee/admin separation, lifecycle, audit and existing Cards extension. Retain legacy groups, schedules, holidays and door restrictions |
| M5.5–5.7, PRs #16–18 | Completed for preparation | Employee service, integrated mobile client and HTTPS build preparation. The in-place lab superseded the disposable-server proposal. No second portal or VM required |
| M5.8, PRs #19–20 | Partial | In-place enrollment, lifecycle, Web CA, owner labels and scoped history accepted. Formal evidence below outstanding |
| Phase 2 M5 controller API | Partial | Employee endpoints do not replace direct controller SQL. M5.9 specification drafted for review only |
| M6 and production | Deferred | Independent security/privacy, replay resistance, hardware security, safe offline policy, reliability, emergency egress, real credentials and key lifecycle. Entra ID mapping/group policy, production hardware and distribution need separate approvals |

## Deployment plan reconciliation

| Plan | Evidence | Remaining action |
|---|---|---|
| 1–2 inventory, trust and recovery | Standard existing host retained. Fresh VM backup and verified package reported | Record actual paths, expiry, renewal owner, VM backup ID, local rollback location and any overrides. No live restore inferred |
| 3–4 additive integration and maintenance | Base 4adbd281, then five-file update 74828587. Updater verification passed. No follow-up schema change | Keep original release and recovery files. Offline interruption tests do not establish a live disaster recovery drill |
| 5 native and HTTPS | Operator verified server chain, IP, TLS and native operation | Record final AV decision, signed-app limitations and client-specific trust records |
| 6 functional and compatibility | Initial 14 checks, then owner/history, isolation, pagination, denial, Cards, Doors, controller and state preservation | Firefox 401 and viewer 403 confirmed. Existing [CARDS-001](../../docs/known-issues/CARDS-001.md) remains separate |
| 6 wider matrix | Workstation tests cover negative TLS, lifecycle, authorization and recovery | No complete live evidence for every legacy screen, profile expiry/rotation, concurrent duplicate handling, distinct reissue ID, background refresh, precise 30/120 s stale/unavailable thresholds, side-by-side M4 launch or live restore. Map prior tests or explicitly disposition residual gaps. Do not repeat destructive checks on the server |

## Shortest closure path

Run the first four evidence tracks in parallel. Record owners, dates, references and exceptions privately. No new deployment is needed for documentation.

1. **Operator** — retain the confirmed Firefox 401 and viewer 403 with no events, backup and rollback references and any uncovered plan criteria. Retain authenticated session details privately.
2. **Independent security reviewer** — [run 49226428923](SECURITY-49226428923.md) failed automated validation. All eight framework hashes matched the baseline, including the five flagged Expo identities. The original summary was unavailable. Independent review of the authorized substitute scan confirmed matching archive hashes, 127/127 explicit OK results and zero detections or reported omissions. Acceptance is recommended pending final human approval. Record the signed-app provenance gap explicitly. Require matching hashes, current definitions, full explicit coverage, no errors or detections, signing linkage and a dated disposition. Never change the historical result.
3. **CA custodian and device owners** — attest encrypted offline key storage, separate passphrase custody, prior-copy disposition and tested recovery. Record public fingerprint, renewal and rollback owner, explicit iPhone trust approval, scope and removal. [Firefox HTTPS](WINDOWS-TRUST.md) is confirmed. Explicit device-wide iPhone trust documentation remains open. OpenSSL key validation and mode 0600 were reported. Offline USB storage, separate recovery custody and backup verification are owner-deferred, never waived.
4. **Project owner** — retain the [upstream statement](https://github.com/sybethiesant/pidoors/blob/a877d70cea0890e5ccc0ec52279a699d9375c472/README.md#license). Obtain written clarification covering the applicable revision, modifications, redistribution, attribution, marks, artwork and third-party notices. No inferred SPDX terms. Keep further derivative integration and distribution on hold pending clearance.
5. **Project and security owners** — reconcile evidence and residual risks, including HTTP bootstrap, shared signing authority and CARDS-001. Record a signed, dated lab-only decision or outstanding blockers. Usability backlog, Android hardware and future controller support do not gate this acceptance. No merge, production authorization or next-phase start is implied.

## Delivery priorities retained

M5.9 is authorized for documentation only while formal M5.8 security closure remains pending. No implementation or migration approval follows. Keep M6 as the independent security gate.

- Prioritize the existing desktop administration portal. Mobile administration is optional. Keep the employee client separate.
- Automate HTTPS issuance, renewal, monitoring and recovery. Prefer publicly trusted certificates and a stable DNS name for BYOD. Provide managed enterprise or private CA alternatives without routine manual employee certificate installation.
- Retain future Microsoft Entra ID SSO, group-based access through the central policy model and native mobile biometrics. None authenticates a controller.
