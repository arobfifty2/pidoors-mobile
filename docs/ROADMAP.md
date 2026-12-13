# Phase 2 delivery plan

**Status as of 13 December 2026:** architecture approved, documentation under review. Implementation requires separate approval. [PR #1](https://github.com/arobfifty2/pidoors-mobile/pull/1) and [draft PR #2](https://github.com/arobfifty2/pidoors-mobile/pull/2) are separate reviews. A TLS merge is not a prerequisite for the isolated diagnostic.

## Proposed sequence

| Milestone | Work after approval | Evidence required to advance |
|---|---|---|
| M0 • Approved scope and provenance | Retain the diagnostic-only boundary. Record the revision tested and resolve the licensing questions in [AGENTS.md](../AGENTS.md). | Reviewers agree on permitted independent work. Record any maintainer clarification before derivative integration. |
| M1 • Reproduce the phone baseline | PR #2's 11 offline tests passed in review. On a separately approved isolated target, repeat HELLO/WORLD and add PING/PONG, invalid writes and restart. | Record exact commit, phone and OS versions, on-device results and gaps using [TESTING.md](TESTING.md). |
| M2 • Recovery and measurement | Simulate transport loss, registration errors and stale callbacks. Evaluate bounded retries. Establish idle and active resource baselines on ARM32. | Repeatable reconnects, clean teardown, no duplicate registrations, documented memory and latency budgets. |
| M3 • Next milestone, React Native diagnostic | Build a foreground synthetic-only client after approval. Compare it with nRF Connect on iPhone and Android. | Both platforms pass the checklist below. Record a go/no-go recommendation. |
| M4 • Deferred hardware portability | Specify common vectors and later evaluate Linux, ESP32-S3 and commercial adapters. | Same replies, offsets, errors and reset behavior. Publish a capability matrix and any unsupported features. |
| M5 • Controller API design | Review the versioned contract, identity model, enrollment trust and synthetic policy fixtures. Only after approval, build a simulator with no database route. | Schema and compatibility tests show idempotency, scoped data, safe failure and absence of direct SQL. |
| M6 • Separate security review | Resolve the deferred requirements below. Review privacy, availability, offline risk, credential recovery and hardware security. | Written approval and independent review before any credential, authorization or hardware integration is considered. |

M3 follows the isolated Pi baseline. M4 remains deferred until separately approved. M5 is an architectural proposal, not a dependency of the BLE experiment. No milestone here includes production deployment.

## M3 handoff for the minimal React Native diagnostic

**Goal:** reproduce the two manual nRF Connect exchanges in an iOS and Android foreground app without modifying the peripheral. Retain nRF Connect as the comparison client.

- Provide one screen with Bluetooth and permission state, scan/stop, a list filtered by the diagnostic service UUID, connect/disconnect, explicit read, HELLO and PING buttons, expected and observed reply, elapsed time and errors. No arbitrary input or stored device identifiers.
- Hide the BLE library behind a typed central adapter with a fake for unit tests. Use the exact UUIDs and byte vectors in [architecture](ARCHITECTURE.md). Serialize discovery, write-with-response and explicit read. Check the returned bytes before displaying success.
- Cancel outstanding work when the user disconnects, permissions change or the app leaves the foreground. Bound retries, ignore stale callbacks, rediscover on reconnect and never silently replay a write.
- Deliver reproducible native development builds with pinned dependency versions, a license inventory, fake-adapter tests and a two-platform comparison sheet. Test denied permission, Bluetooth off, peer loss, timeout and manual reconnect. No background scanning, login, biometrics, credentials, authorization, controller API or hardware output.
- Accept only if both platforms match the reference replies, show useful failures, recover cleanly and release subscriptions. Record battery and latency observations. Defer bridge selection if either platform needs unsupported workarounds.

## Dependencies by stage

- **Current diagnostic:** existing PR #2, Python 3.13.5, BlueZ, system D-Bus and Debian [python3-dbus-next](https://packages.debian.org/trixie/python3-dbus-next) or its isolated Python equivalent dbus-next 0.2.3. Use one packaging route. Python unittest covers offline tests. The management server and PiDoors daemon are unnecessary.
- **Manual validation:** an isolated powered LE peripheral, ordinary lab user with appropriate D-Bus permissions, nRF Connect and a real iPhone. Add Android for parity. Do not grant broad permissions or attach door equipment.
- **Portability:** ESP-IDF and NimBLE for ESP32-S3. A commercial device requires documented programmable interfaces and acceptable SDK terms. No universal support claim.
- **Mobile evaluation:** TypeScript, React Native, a maintained native BLE bridge, platform build tools, signing and physical test phones. No packages selected for production.
- **API simulation:** OpenAPI, synthetic fixtures, fake clock, disposable test certificates, mock HTTPS service and contract runner. No controller database client or production access.

## Deferred work and owners to nominate

| Workstream | Decision to record |
|---|---|
| Hardware-independent controller API | Service owner, scope, version negotiation, errors, audit ownership and legacy migration |
| ESP32-S3 and alternative controllers | Supported BLE capabilities, memory limits, SDK licensing and firmware support windows |
| Production hardware security | Key protection, boot integrity, update provenance, recovery and physical exposure |
| Smartphone biometrics | Native user verification, fallback policy, accessibility and lost-device recovery |
| Microsoft Entra ID | Tenant boundaries, account mapping, deprovisioning and outage behavior |
| Credential lifecycle | Issuance, secure storage, activation, expiry, replacement, revocation and offline policy |

## Approval gates

The independent diagnostic boundary, hardware independence, foreground-first evaluation and future API-only communication are approved design directions. ESP32-S3, alternative production controllers, native credential handling, biometrics and Entra ID remain deferred. Require documented licensing clarification before derivative integration or distribution. Production use also requires the reliability, security and emergency egress evaluations in [SECURITY.md](SECURITY.md).
