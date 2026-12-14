# Proposed M5.9 · Hardware-independent controller API contract

**Status update.** Contract drafting was authorized separately. See the [M5.9 specification](../m59/CONTRACT.md). The original proposal below remains the design baseline. M5.8 gates remain open and block implementation.

**Review only. No service, schema, firmware, build, controller test or migration is authorized.** Complete M5.8 sign-off before implementation. This recovers the [Phase 2 controller objective](https://github.com/arobfifty2/pidoors-mobile/blob/c4c22248179d993a553ede71058782f40a7aabbe/docs/ARCHITECTURE.md) and retains M6 as an independent security gate.

## Boundary

The existing PHP service and MariaDB remain the management authority. The portal manages identities and policy. Employee clients cannot register controllers. The existing controller keeps its current verified SQL path unchanged. A future controller client would depend only on a versioned HTTPS contract and its own approved identity, with no SQL credentials, administrative sessions or employee tokens. No dual writers.

The portable contract deals in opaque controller and resource IDs, capabilities, revisions and UTC timestamps. Keep Linux, Pi, ESP32-S3 and vendor transport, storage, clock and telemetry specifics behind adapters. Wiegand, NFC, BLE diagnostics, GPIO and relay behavior remain outside this contract. A commercial device without required capabilities needs separate assessment.

## Contract decisions for review

| Proposed operation | Required semantics |
|---|---|
| POST /controller/v1/registrations | Bind a pre-approved identity to allowed resources and negotiate compatible capabilities. Registration cannot grant itself trust. Evaluate mutual TLS, individual renewal and revocation separately from the existing controller CA |
| PUT /controller/v1/health | Boot ID, monotonic sequence, version, last applied revision and sanitized fault code. Duplicate reports do not advance freshness. Record receipt time on the server |
| GET /controller/v1/config | Return scoped synthetic configuration, schema version, ETag, revision and expiry. Validate before atomic replacement. A 304 does not renew expired authority |
| POST /controller/v1/events | Bounded synthetic batches, durable per-event deduplication, explicit acknowledgments, correlation and loss reporting. No credential material or employee directory |
| POST /controller/v1/evaluations | Reserved for later review only. No decision endpoint in the first slice. Any future evidence must be independently verified against current server policy. No offline grant or command channel |

Track connectivity (unknown, online, stale, offline) separately from synchronization (unknown, pending, current, expired, error). A recent heartbeat with an old revision means online and pending. An offline controller retains only a last-known observation. Existing group, schedule, holiday or door restriction changes must invalidate affected policy revisions under one authority.

## Review sequence and exit criteria

1. Inventory current reads, registration, synchronization, health and event writes against the contract. Identify compatibility gaps and data that must never leave the server. Agree on identity provisioning, revocation, version negotiation, request limits and privacy retention.
2. After separate approval, draft a machine-readable specification, example fictional messages and expected results. Include unknown versions, wrong scope, revoked identities, expired data, duplicate or reordered reports, clock skew, disconnect and recovery. Define bounded retries and backoff. No implementation at this stage.
3. Require reviewers to trace every resource to an approved controller, every revision to a source of authority and every retry to an idempotent outcome. A lost connection or invalid response cannot create a successful decision. Show that the same examples fit Linux and constrained adapters without platform fields.
4. Submit a separate decision for a future offline contract simulator with no SQL or physical interfaces. Require independent M6 review before live integration. Any later transition needs explicit parity evidence, a single active writer and a tested return to the existing controller path. Existing deployment remains the default.

The original decision was to approve contract drafting only, using registration, health, configuration and synthetic event receipts as the first scope.
