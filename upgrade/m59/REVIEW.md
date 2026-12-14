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
| A8 | Lost receipt, identical event retry after reboot, changed ID content, duplicate within batch, foreign resource, transaction failure or partial acknowledgment | Exactly one stored event per accepted ID. Reject conflicting or invalid batch atomically. No unconfirmed success. Account separately for local abandonment |
| A9 | Outage, rate limit, queue overflow, time reset and recovery | Bounded retries, visible loss count, no stale relabeling. Reconcile before replay and deny superseded sessions |
| A10 | Viewer, employee, mixed identity, forged scope or controller attempts administrative changes | Deny with no state change. Audit sanitized outcome. No personal data, credentials or private keys in diagnostics |
| A11 | Repeat all examples with no SQL route and no hardware adapter | Same protocol results independent of platform. No physical action, BLE authorization or direct SQL access |

## Fictional example sequence and validation record

[Examples](examples.json) are selected exchanges, not a packet capture. Assume approved identity, trusted time and an unchanged resource assignment. Exchanges 1–4 register generation 12, apply revision 7, report health and reuse the ETag. Exchange 5 shows the server's committed acknowledgment lost in transit. Exchange 6 is a separate negative health fixture changing the same sequence. Exchanges 7–8 show a restart at generation 13 and revision 8. Assume the new applied revision was reported before retry. Exchange 9 returns a historical receipt for the original ID without another insertion. Exchange 10 changes the ID to an unseen one under revision 7 and receives 409. No snapshots grant rights.

Draft 2 passed full OpenAPI 3.1 document validation with Redocly CLI 1.34.5 (lint --extends=spec). Ajv 8.17.1 in JSON Schema 2020-12 mode with ajv-formats 3.0.1 compiled all 22 component schemas after local reference resolution. All ten examples passed declared HTTP status, header, body, format and compact UTF-8 body size checks. Selected cross-example assertions checked session changes, sequence reuse, ETag linkage, revision progression and lost-acknowledgment fixture consistency. Validation tools were isolated from project dependencies.

These checks do not cover every error response with an example, verify random entropy or execute the state machine, durable writes, clock trust, concurrency, transport or hardware. No simulator exists in this revision.

## M5.10 acceptance criteria · design only

Retain A1–A11. Additionally require all of the following before accepting a future isolated simulator.

| ID | Deterministic fixture | Required evidence |
|---|---|---|
| B1 | Cut power before and after counter persistence, before and after server registration commit, and before receipt persistence | Recover without administration using a valid key, trusted time and intact durable state. Accept gaps. Exact active retry keeps one session. Stale registrations cannot reclaim it |
| B2 | Deliver an old writer's mutation across a generation change, race equal generations with different IDs, then roll back local counter state | At most one committed writer per fence. Reject superseded commits and conflicting reuse. No automatic counter race or silent recovery from corrupted state |
| B3 | Commit revision 7 event, drop ACK, advance to 8 and reboot. Repeat with initial transaction aborted | With unchanged scope, first case returns historical ACK with one row and one original event audit. Second case returns 409 with zero rows. Neither case rewrites the revision |
| B4 | Revoke scope before retry, alter a known payload, mix a prior receipt with an invalid new item, expire a queued item | 403 without existence disclosure for removed scope, 409 for changed content, no partial acceptance. Reconcile individual authorized receipts, count local loss once and never count a replay as new |
| B5 | Start with no RTC, replay a time assertion, vary transit delay and drift, cross a validity boundary, restore a trusted source | Block communications requiring trusted time while ambiguous. Reject stale, delayed or invalid evidence. Resume automatically only after bounded authenticated time and full trust checks. Never extend leases |
| B6 | Exercise limits at and just beyond the allowed values, duplicate JSON keys and unequal records sharing one ID | Report distinct parser, schema and semantic failures. No rejected request mutates domain state. Cover every documented HTTP failure status and bodyless 304 |

Run the same seed and virtual timeline twice. Require identical sanitized traces showing generations, fence changes, session state, committed and acknowledged IDs, queue losses, revisions and error codes. Compare outcomes against a written oracle for every case. Record unresolved mismatches as failures. No sockets, wall-clock dependencies, real keys, hardware or SQL.

## Decisions for reviewers

1. Confirm mutual TLS termination and binding at the existing server boundary, how verified identity reaches PHP safely, certificate issuer ownership, secure time bootstrap and revocation freshness. No client-supplied forwarding header can establish identity.
2. Set minimum memory, time accuracy, batch limits, polling budgets, snapshot expiry, retention and boot tombstone bounds from measured evidence. Decide if constrained clients require a future negotiated encoding or pagination.
3. Define how current policy changes produce consistent revisions, which staff roles can approve device changes, whether dual approval is required and how audit retention meets privacy requirements.
4. Resolve identity recovery after storage loss, gateway responsibility, platform SDK licensing, legacy parity metrics and rollback ownership. Do not treat offline access, production credentials or enforcement as approved.

## Next milestone recommendation

After [M5.8 sign-offs](../m58/CLOSEOUT.md), licensing clearance and separate approval, propose **M5.10 · offline contract conformance simulator**. Limit it to local deterministic fixtures, a fake clock and fault injection for A1–A11 and B1–B6, without sockets, real identities, SQL, radio, native builds or hardware. Mocked trust outcomes cannot establish TLS interoperability. Submit results and residual gaps for review. Preserve M6 independent security, privacy and safety review before any live integration. No implementation is requested by this draft. M5.8 remains open, including deferred offline CA storage, separate recovery custody and verification, explicit iPhone trust documentation, licensing clarification, signed-app provenance limits and final human security approvals.
