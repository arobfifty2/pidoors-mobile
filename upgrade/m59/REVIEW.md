# M5.9 review and acceptance plan

Read with the [contract](CONTRACT.md), [schema](openapi.json) and [examples](examples.json). This is a design assessment. No controller has demonstrated v1 compatibility. Timing, sizes and retention are proposed test values, not measurements or promises.

## Portability

| Candidate | Evidence | Conditions before claiming support |
|---|---|---|
| Raspberry Pi Zero 2 W, ARM32 | Existing PiDoors SQL TLS, registration, cache sync and separate BLE diagnostic were operator-verified. Neither used this API | First reference candidate. Measure Python TLS memory and CPU, trusted time at boot, restart persistence, certificate rotation and coexistence with unchanged reader functions. Confirm a viable key protection strategy |
| Other Linux | Shared concepts only | Repeat contract, TLS, storage, clock, resource and lifecycle tests on each target. Avoid dependencies on systemd, BlueZ, GPIO or Python in the wire protocol |
| ESP32 family including ESP32-S3 | Theoretical. No firmware or board test | Select exact board, network transport and SDK. Budget TLS handshake, chain, bounded JSON, simultaneous staged/current config and queue. Measure peak heap, flash wear, reset behavior, provisioning, secure storage, firmware integrity and trusted time. Reject unsupported limits without truncation |
| Commercial Bluetooth controllers | Theoretical and vendor-dependent. BLE support alone proves no HTTPS capability | Require documented programmable interface, per-device key custody, authenticated outbound networking, update lifecycle, SDK rights, revocation and conformance. A vendor gateway changes the trust boundary and needs separate review and per-device isolation. Closed devices without a supported path stay unsupported |

No Bluetooth transport, reader format or hardware output is required by v1. Use identical synthetic vectors across platforms. A capability declaration is a claim, never proof or a permission.

## Compatibility and migration constraints

| Current responsibility | Future mapping | Unresolved before migration |
|---|---|---|
| Direct SQL registration and status updates | Pre-approved identity, registration and health | Existing row mapping, health thresholds and source-of-truth transition |
| Local cache and policy dependencies | Scoped revisions and atomic synchronization | Policy parity, offline risk, groups, schedules, holiday and door restriction semantics. Synthetic snapshots cannot replace today's cache |
| Event writes and audit | Deduplicated synthetic receipts | Durable event parity, reconciliation, retention and loss handling |
| Existing physical Cards, Wiegand, NFC, controller behavior and emergency egress | Outside the proposed API | Preserve unchanged. Separate approvals and safety review required. No physical migration in this milestone |

A later approved transition must inventory all SQL dependencies, compare synthetic results without live writes, demonstrate version coexistence and document a reversible per-controller cutover. Fence old writers before enabling any successor. Record the final revision and receipt watermark, reconcile pending records and prove exactly one writer. On rollback fence the successor, reconcile intervening changes and restore the approved previous path under operator control. No automatic SQL fallback. Retire controller database grants and connectivity only after separately accepted parity and recovery evidence. The server keeps MariaDB internal.

## Acceptance cases for future isolated tests

Use fake time, fictional identities, an in-memory transport and synthetic fixtures. These are expected outcomes, not executed runtime tests.

| ID | Stimulus | Required result |
|---|---|---|
| A1 | Unknown, expired, revoked, wrong-purpose or wrong-name certificate, stale revocation data, redirect or clock uncertainty | Reject before processing. No scope disclosure or fallback. Valid rotation retires old sessions |
| A2 | Approved registration retried after dropped reply, changed body, retired boot or concurrent writers | Stable original receipt, conflict on changed content, no resurrection and one fenced writer |
| A3 | Unsupported version, missing required feature, optional events disabled or config larger than declared | Explicit refusal of incompatible contract or operation. No downgrade or partial snapshot |
| A4 | Repeat the example heartbeat unchanged, then change content at same sequence | Original receipt without freshness change, then 409. At 59/60/179/180 seconds expect online/stale/stale/offline |
| A5 | Report applied 7 against desired 8, then lose contact | Online and pending can coexist. Last observation labeled on loss. No assumed sync from connectivity alone |
| A6 | Wrong controller, expired snapshot, lower policy revision, changed content at equal revision, interrupted persistence or 304 after expiry | No invalid publication or lease extension. Preserve prior bytes for diagnosis. Require full refresh when needed |
| A7 | Change group, schedule, holiday or door restriction, then remove final assignment | Affected revisions advance. Earlier validators cannot return stale 304. Empty resource list replaces prior set |
| A8 | Lost receipt, identical event retry after reboot, changed ID content, duplicate within batch, foreign resource, transaction failure or partial acknowledgment | Exactly one stored event per accepted ID. Reject conflicting or invalid batch atomically. No unconfirmed deletion |
| A9 | Outage, rate limit, queue overflow, time reset and recovery | Bounded retries, visible loss count, no stale relabeling. Reconcile before replay and deny superseded sessions |
| A10 | Viewer, employee, mixed identity, forged scope or controller attempts administrative changes | Deny with no state change. Audit sanitized outcome. No personal data, credentials or private keys in diagnostics |
| A11 | Repeat all examples with no SQL route and no hardware adapter | Same protocol results independent of platform. No physical action, BLE authorization or direct SQL access |

## Decisions for reviewers

1. Confirm mutual TLS termination and binding at the existing server boundary, how verified identity reaches PHP safely, certificate issuer ownership, secure time bootstrap and revocation freshness. No client-supplied forwarding header can establish identity.
2. Set minimum memory, time accuracy, batch limits, polling budgets, snapshot expiry, retention and boot tombstone bounds from measured evidence. Decide if constrained clients require a future negotiated encoding or pagination.
3. Define how current policy changes produce consistent revisions, which staff roles can approve device changes, whether dual approval is required and how audit retention meets privacy requirements.
4. Resolve identity recovery after storage loss, gateway responsibility, platform SDK licensing, legacy parity metrics and rollback ownership. Do not treat offline access, production credentials or enforcement as approved.

## Next milestone recommendation

After [M5.8 sign-offs](../m58/CLOSEOUT.md), licensing clearance and separate approval, propose **M5.10 · offline contract conformance simulator**. Limit it to local deterministic fixtures, a fake clock and fault injection for A1–A11, without sockets, real identities, SQL, radio, native builds or hardware. Mocked trust outcomes cannot establish TLS interoperability. Submit results and residual gaps for review. Preserve M6 independent security, privacy and safety review before any live integration. No implementation is requested by this draft.
