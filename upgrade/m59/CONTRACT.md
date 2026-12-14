# M5.9 · Controller API v1.0 draft 2

**Documentation only.** Review the [OpenAPI contract](openapi.json), [fictional exchanges](examples.json) and [portability and acceptance review](REVIEW.md) together. No endpoint exists under this proposal. [Original proposal](../m58/CONTROLLER-API-PROPOSAL.md) and [Phase 2 architecture](https://github.com/arobfifty2/pidoors-mobile/blob/c4c22248179d993a553ede71058782f40a7aabbe/docs/ARCHITECTURE.md) govern this draft. [M5.8 closure](../m58/CLOSEOUT.md) remains pending.

## Boundary and assumptions

Existing desktop portal → PHP management authority → server-owned MariaDB. A future controller initiates outbound HTTPS to that authority through a device-specific adapter. Its only data are its own registration, health, synthetic configuration and event receipts. No SQL client, database route or database password is required on that future path. Keep the current verified SQL installation and physical behavior unchanged until a separately approved migration.

Assume one active boot session per logical controller, an authoritative server clock and a recoverable source of trusted time. Mutual TLS is proposed for review. Identity comes from the validated client certificate binding, never a body field, IP, advertised Bluetooth identity, administrative cookie or employee token. Reject mixed authentication. No inbound commands, employee directory, access decisions, reader messages or outputs. The earlier evaluations idea remains reserved and unavailable.

## Common rules

- HTTPS only, strict chain, purpose, validity and DNS/IP SAN checks. No redirects, plaintext fallback, expired trust or automatic enrollment on first connection. Reject an uncertain clock before registration. Clients must reject an unexpected authority even after a redirect.
- UTF-8 JSON objects, no duplicate keys, unknown request fields, compression or query parameters. Maximum 16,384 bytes per body, 4,096 for registration and health exchanges. Count serialized UTF-8 octets excluding transport headers. Config is additionally capped by maxConfigBytes (512–16,384). GET has no body. Bound before parsing. UTC timestamps end in Z.
- Opaque identifiers are case sensitive. Request, boot, session, event and correlation IDs use req-, boot-, sess-, evt- and trace- respectively followed by exactly 32 lowercase hex digits from 128 random bits. Session IDs are correlation handles, never bearer credentials. Controller and resource references start with a lowercase ASCII letter followed by 0–47 lowercase letters, digits or hyphens. Examples use predictable fictional values solely for review.
- Positive counters and revisions range from 1 to 2,147,483,647. Only appliedRevision and lostEvents also permit zero. Negotiate 1–8 distinct offered versions and 1–3 distinct known capabilities. Config carries at most 32 unique resources. The ETag is one quoted strong token of 1–64 lowercase letters, digits or hyphens.
- Major version in path. Select highest mutually supported exact minor, currently 1.0. Add optional fields only through a negotiated newer minor. Reject unknown required fields or incompatible versions without partially applying a response. Breaking changes require a new major path, explicit support window and rollback review. Never infer support from hardware type.
- Check certificate binding, enabled status, active session and current assignment on every operation, including retries and conditional reads. Serialize changes per controller. Audit domain mutations and their receipts in the same durable transaction. Return success only after commit. Reject without mutation if storage or mandatory audit fails. Replays return historical receipts only, never new authority.
- TLS rejection can precede HTTP. For HTTP errors use the status-specific Error schema and a server correlation ID. 400 invalid, 403 forbidden, 409 session or conflict, 412 incompatible, 413 too-large, 415 media, 429 rate and 503 unavailable. Do not disclose other controllers or certificate details. Rate-limit by approved identity and service capacity. HTTP 429 and 503 may include Retry-After in whole seconds (0–2,147,483,647). An outage with no response is not an acknowledgment.

## Validation boundary

[OpenAPI](openapi.json) defines status-specific bodies and declared headers. For GET config there is no request body or 415. The only bodyless success is config 304. A TLS failure is outside HTTP. JSON Schema checks field presence, types, patterns, formats with a format-aware validator, numeric bounds, array lengths and whole-value uniqueness. A 409 can carry session or conflict. Reject unrecognized HTTP outcomes as unsuccessful.

Transport and parser checks cover byte counts, content type, duplicate JSON keys and authenticated TLS. Semantic checks cover randomness, membership, ordering, time, equality of IDs across messages, uniqueness by event ID even for unequal objects, current scope, counter durability, negotiated limits and atomicity. Schema validity alone does not imply acceptance.

## 1 · POST /controller/v1/registrations

An authorized administrator first approves a logical identity, key binding, capability ceiling and resource assignments through a separate management process. The device advertises bootGeneration, versions, capabilities, boot ID, request ID and maximum config size. The server intersects approved and advertised features. Require health and config. Events are optional. Return 412 incompatible for a missing required capability, no common version or configuration exceeding the device ceiling. Use 413 for an oversized incoming body. Never silently truncate.

Return 200 with the stable controller ID, session ID, version, negotiated capabilities and server time. Registration cannot add assignments. Each controller has one exclusive local writer and a durable monotonic bootGeneration bound to its provisioned identity. Protect the key and counter against cloning and rollback. Persist a new generation, boot ID, request ID and immutable request atomically before first transmission on each writer start. Increment on restart, not on network retry. Gaps are valid after interrupted writes. Never reuse a generation with new content.

Serialize registration and all mutations against the same controller fence. Check binding and revocation first. Compare against the highest committed generation, initially zero.

| Request | Server action |
|---|---|
| Higher generation, fresh IDs, approved key and valid negotiation | Automatically replace the session in one transaction. Persist generation, IDs, request digest, new session and receipt. Fence the former session before returning 200 |
| Same generation, identical active request | Replay original 200 and session without refreshing freshness or issuing a second session |
| Same generation with different content or reused IDs | 409 conflict. No change to the active writer |
| Older generation, retired session or stale writer | 409 session. Never reopen it |

Recheck the session fence at commit, including on in-flight requests. Responses for an old session are discarded locally. Resolve a registration timeout by retrying the persisted request unchanged. After a power cut the new exclusive writer may advance again even if the prior acknowledgment was lost. Routine reboots require no administrator. A network reconnect uses the existing session while valid. On a fenced response the old writer stops and must never increment to win a race. Unexplained conflicts, counter loss, exhaustion, suspected cloning or invalid identity require controlled recovery. Keep durable generation and retired-ID records for the identity lifetime. Counter ordering serializes writers but cannot prove physical uniqueness if a private key is copied.

## 2 · PUT /controller/v1/health

After registration supply X-Controller-Session on every request. Boot ID must match. Start sequence at 1 per session and increase, allowing gaps. Record server receipt time, reported applied revision (0 means none), bounded fault code and lostEvents, the cumulative local abandonment count for this boot. Preserve unresolved prior-boot totals locally for reconciliation. Reject a future revision or decreasing counter. Return 200 with sequence, authoritative desired revision and original receipt time. Repeating the latest identical sequence returns its original receipt without advancing freshness. Reject earlier sequences or changed content under the same sequence with 409. Rotate the boot session before counter exhaustion.

Draft timing for synthetic tests only: report every 30 seconds. Measure age from the last newly accepted health receipt using server elapsed time. Never seen in this session means unknown. Age under 60 seconds means online, 60 to under 180 stale, then offline. A duplicate, registration or config fetch cannot refresh health.

Track sync independently. No observation means unknown. A reported rejection means error. An expired observed snapshot means expired. Zero or an older revision means pending. Only a matching, unexpired applied revision without a config or clock fault is current. Apply in that precedence order. While stale or offline label the result last observed and show its timestamp. Never infer active enforcement or live state from a download.

## 3 · GET /controller/v1/config

Return 200 with a complete synthetic snapshot and strong ETag scoped to controller, negotiated representation and revision. Validate identity and scope before evaluating If-None-Match. A matching current representation may return 304 with the same ETag and no body. Do not extend expiry. An invalid or expired local copy requires an unconditional fetch. Never send an expired snapshot as current.

Every effective assignment, capability, schema, validity window or policy dependency change produces a new monotonically increasing controller revision. Changes to applicable groups, schedules, holidays or door restrictions invalidate the corresponding central policy revision and all affected snapshots. Policy remains server-owned. No duplicate rules, rights or credentials are distributed. Increment revision even when restoring earlier content. Revisions never wrap or reset silently.

Check identity, negotiated version, size, unique scoped references, revision and validity before atomic replacement. Require issuedAt at or before trusted now and now strictly before expiresAt. Draft lifetime maximum 15 minutes. Reject a lower revision, lower policy revision or same revision with changed contents. An empty resource set removes prior assignments. Persist snapshot and ETag together before reporting success. On failure preserve last good data for diagnosis only. Report error and retry. Fetch on registration, desired revision change and before expiry. Server renewals issue a higher revision.

## 4 · POST /controller/v1/events

Only negotiated events are allowed. Submit 1–16 fictional telemetry records. No decisions, free text, card data, employee IDs or biometric material. Use one transaction and the following order.

1. Validate schema, byte limits and unique event IDs within the batch. Authenticate the current enabled identity and active session. Check current resource scope for every record before any receipt lookup. Removed scope returns 403 forbidden without disclosing prior receipt existence.
2. Look up each (stable controller ID, event ID) across sessions. Compare all parsed event fields exactly, including original timestamp string and revision, ignoring JSON whitespace and field order. A different payload for a known ID is 409 conflict. An exact match is a historical receipt, even after revision or expiry changes. Do not reinsert, increment event counts, refresh original timestamps or confer current authority.
3. For an unseen ID only, require the current effective, unexpired revision and resource assignment. observedAt must be inside that snapshot window and no later than trusted server time. Stale or future revision returns 409 conflict. Invalid observation time returns 400 invalid. Never backfill under a newer revision.
4. Recheck scope, revision for new rows and session fence at commit. Enforce unique keys across concurrent deliveries. Persist new rows, immutable receipts and corresponding audit entries together. If any item fails, commit no new items and acknowledge none. Existing receipts survive. On success return 200 with every submitted ID exactly once in request order. receivedAt is this batch's processing time. A replay can therefore have a different batch time.

The sender persists original bytes and IDs before send. Remove pending items only after a complete matching acknowledgment from the current session. On timeout or incomplete reply replay unchanged within the retry window. After a mixed-batch conflict, reconcile by retrying original records individually under the same constraints. Never split to probe a forbidden scope. Count an exact receipt once. Permanently refused or expired pending items are unresolved deliveries, not proof that the server lost an event. Increment lostEvents once per abandoned local record, not per retry. Server accounting counts committed unique events only.

Queue at most 64 records for up to 15 minutes from initial enqueue across restarts. Drop oldest first. Bound unresolved counters and persist accounting across power loss. Retain receipts at least 24 hours, longer than retry and snapshot lifetimes. Never reset retry age after time loss. If age cannot be established, hold for trusted-time recovery or abandon with loss accounting.

## Trusted time before TLS

A device without a reliable clock must have a separately provisioned trust anchor for time or an approved protected clock. No time endpoint is added here. On cold boot, suspend registration, snapshot use and event production until UTC is trustworthy. A stored authenticated high-water mark is a lower bound only. File timestamps, an unsigned network clock, certificate dates and an unauthenticated serverTime are insufficient.

For clockless devices the proposed bootstrap is an independently authenticated time assertion from a deployment-approved source. Validate its signature with the provisioned time key without relying on wall-clock TLS, bind it to a fresh unpredictable single-use nonce, bound round-trip delay using monotonic elapsed time and reject replay or rollback below the protected floor. Include source uncertainty and transit delay. Advance the floor atomically. Require the entire estimated UTC interval to fit within certificate and snapshot validity. Never bypass normal TLS checks. Registration serverTime is diagnostic only, especially on receipt replay.

While running, increase uncertainty with oscillator drift. After clock reset, excessive uncertainty or conflicting sources, suspend affected operations, reacquire trustworthy time with bounded retries, then revalidate TLS, revocation, session, config and queue age. Automatic recovery is expected when the source returns. An absent trust anchor, corrupted protected state or unauthenticated source cannot authorize bootstrap. Source selection, maximum uncertainty and secure time-key rollover remain deployment decisions.

## Recovery and certificate lifecycle

- On transient loss use a 10-second request timeout and exponential retry delay starting at 1 second, capped at 60 seconds with bounded jitter. Honor longer Retry-After by pausing. After six failed attempts enter degraded mode and probe at most every five minutes. Respect expiry and queue limits throughout. No operation grants offline rights.
- On reconnect revalidate TLS, identity and session, reconcile config, report the applied revision, then retry retained records unchanged under the receipt rules, including historical revisions. On 409 session stop the superseded writer. Follow the generation rules above. On payload conflict reconcile local state. Never retry a permanent error in a tight loop. Revocation or invalid trust blocks traffic pending authorized repair.
- Separate server HTTPS, controller client identity and legacy MariaDB trust. Prefer automated public HTTPS issuance and renewal on a stable DNS name for BYOD. Managed enterprise PKI or private CA distribution must use approved automated trust management. No routine manual employee certificate installation. Monitor renewal, validate the replacement chain and identity before cutover, preserve a valid rollback pair and alert before expiry. No changes to existing certificates.
- For new controllers generate a unique device key locally, preferably non-exportable. Require authenticated out-of-band inventory approval, proof of possession and a unique issuer-bound clientAuth identity before issuance. Protect signer keys separately. Never share keys across devices or embed them in images. Renew automatically before expiry with authenticated proof, bounded overlap and auditable cutover. Fence the old session, confirm new binding and retire the old certificate. Never reinstate a compromised key as rollback.
- On compromise or retirement disable binding and sessions immediately, revoke at the issuer and check current revocation state including resumed connections. Fail closed on unknown or stale status. Re-enrollment requires new keys and approval. A lost device cannot renew itself. Record certificate references and dates, never private material.

## Administration and privacy

Desktop administration remains primary. An authorized server administrator controls assignments, enrollment and revocation with existing role checks and CSRF protection. Scope monitoring separately from mutation. Employees, viewers and controller identities have no device-administration authority. Future Entra SSO, group mapping and native mobile biometrics remain independent roadmap items.

Record UTC receipt time, opaque actor and controller references, action, outcome, correlation ID and previous/new revisions for changes. Log denials without raw payloads. Restrict audit access, protect integrity, minimize retention and document deletion obligations. Distinguish operator actions from device reports. Never log secrets, certificate bodies, network identifiers beyond operational need or employee data. Retention and exceptional access require security review.
