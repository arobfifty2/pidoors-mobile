# M5.2 v1 contract for review

Specification only. No routes exist in this change. JSON, UTC RFC 3339 timestamps, opaque string IDs on the wire, integer revisions. Fixture integers are internal keys. No cross-tenant or remote service dependency. Existing /api routes and payloads stay untouched.

## Authority

The self-hosted management server owns employee state, permissions and policy revisions. A single decision uses one presented credential, one authoritative server policy and site time. Never union cards, device ownership, panel roles, directory memberships or employee records. A card link is metadata only.

* Physical branch keeps the 0.4.11 evaluator and cache rules, including direct names, legacy wildcard, explicit group membership, validity, schedules, holiday and special restrictions. Preserve scan limits, PIN, master and anti-passback behavior. Do not infer mobile behavior from those exceptions. Full evaluator parity is required before replacing any physical path.
* Mobile branch requires an enabled employee, matching bound device, active unexpired credential and exactly one explicit assignment referencing existing group and schedule. Require an explicitly listed door, matching schedule window, applicable door restrictions and no denying holiday. Missing, ambiguous or stale policy denies. Do not map mobile IDs into cards. Deleting either policy parent clears its reference and denies until an audited assignment is restored. Group or schedule edits must invalidate dependent policy revisions, including legacy edits, before mobile enforcement ships.
* Online and future offline evaluation must use the same server-owned rule set and revision. No local grant editing. No offline mobile grant until an independently reviewed expiry and propagation policy exists. Revocation is immediate centrally. Report pending propagation separately.

## HTTP surfaces

Administrative prefix `/api/v1/admin`. Recheck active panel account and administrator privileges server-side per request. Require current browser session and CSRF on writes, including bulk operations. Existing panel-only users gain no employee authority. Reject unknown request fields.

| Method and relative path | Request | Success payload |
| --- | --- | --- |
| GET /employees | cursor?, limit 1..100 | items of {id,label,enabled}, nextCursor |
| GET /employees/{id} | none | {id,label,enabled,cardRefs,devices,credentials,enrollments} |
| POST /employees | {label} | 201 employee |
| POST /employees/{id}/cards | {cardPk} | 201 link, conflicts require human review |
| POST /employees/{id}/enrollments | {expiresAt} | 201 enrollment, delivery separate |
| POST /enrollments/{id}/cancel | {reasonCode} | enrollment |
| POST /devices/{id}/credentials | {expiresAt} | 201 credential, no policy by default |
| POST /credentials/{id}/suspend or /reinstate or /revoke | {reasonCode} | updated credential |
| POST /credentials/{id}/reissue | {deviceId,expiresAt,reasonCode} | 201 new credential, no inherited assignment |
| PUT /credentials/{id}/policy | {groupId,scheduleId,reasonCode} | policy and updated credential revision |
| DELETE /credentials/{id}/policy | none | 204 |
| POST /devices/{id}/revoke | {reasonCode} | device and propagation status |
| GET /events | cursor?, limit?, subjectId?, subjectKind? | redacted lifecycle events, nextCursor |
| GET /controllers/{id}/health | none | health projection below |

Employee prefix `/api/v1/me`. Use a separately authenticated employee context with scoped device binding. Identity proof, invitation delivery and token protocol require a later security decision. No panel session exchange. Resolve employee from trusted context only, never a request employeeId. No panel, grant, audit, credential administration or controller routes.

| Method and relative path | Request | Success payload |
| --- | --- | --- |
| GET /enrollments | none | own pending summaries |
| POST /enrollments/{id}/accept | {invitationProof,deviceBindingProof} | 201 {enrollment,device}, no automatic issuance |
| GET /devices | none | own {id,state,revision} items |
| GET /credentials | none | own {id,deviceId,state,expiresAt,revision} items |

Enrollment = {id,state,expiresAt,revision}. Device = {id,state,revision}. Credential = {id,deviceId,state,expiresAt,revision}. Lists contain no raw proofs, panel data, internal identifiers for unrelated people or private key material. Return 200 unless marked. Do not log proofs. Require verified TLS, rate limits and no-store responses. An employee identity must be verified independently of the invitation.

Example synthetic request

    POST /api/v1/admin/credentials/demo-61/suspend
    If-Match: "1"
    Idempotency-Key: test-request-01
    Content-Type: application/json

    {"reasonCode":"fixture"}

Expected response in an authorized test session with CSRF

    200 OK
    ETag: "2"

    {"id":"demo-61","deviceId":"demo-51","state":"suspended","expiresAt":"2032-01-01T00:00:00Z","revision":2}

Errors use {error:{code,requestId}}. 400 malformed, 401 missing identity, 403 wrong role or CSRF, 404 absent or non-owned resource, 409 duplicate pending, conflicting key or invalid transition, 410 expired invitation for verified owner, 412 stale revision, 422 invalid input, 428 missing required precondition, 429 rate limited, 503 unavailable authority or audit failure. Never report success on partial completion.

## State and atomicity

[rules.json](rules.json) defines source states, resulting state and permitted actor for each transition. Absent is conceptual. Bind and expire are internal only. Expiry uses server time at or after the deadline irrespective of cleanup jobs.

1. One pending invitation per employee. Expire a past-due row before replacement. Acceptance locks the pending row, verifies owner and proofs, consumes it and binds exactly one fresh device in one transaction. Another device needs another invitation. Canceled, accepted and expired invitations are terminal.
2. Issue only to a bound device of an enabled employee. At most one active or suspended issuance per device. Suspend and reinstate before expiry only. Revoked and expired records stay terminal. Reissue creates one distinct successor for the same employee with a new ID, after checking device eligibility. No resurrection.
3. Device revocation is terminal and makes every attached credential ineffective independently of stored lifecycle state. Revoking one credential leaves its device, other devices and physical cards alone. Explicitly revoke or expire any old issuance before reissue.
4. Require Idempotency-Key on writes and If-Match on existing targets, including parent-scoped creates. Check authorization before replay. Bind replay to actor, operation, target and canonical request digest. Same key and input returns original result. Different input conflicts. Lock affected rows in stable order, check owner, revision, time and dependencies again, update and append events in one InnoDB transaction. Any failure rolls back explicitly. Denied attempts use a separate redacted security log.
5. Each changed entity gets an immutable event with unique event ID, shared operation correlation ID, principal type and ID, subject, action, revision, UTC, reason and safe before/after values. Restrict audit writes to append. Project into Audit Log. The fixture models one event per request ID only. A durable replay ledger, shared correlation, employee/link events, aggregate revisions and least-privilege grants are prerequisites for implementation. SQL constraints alone do not implement the contract.

## Controller health

Return {connectivity,lastSeenAt,heartbeatSeconds,sync,targetRevision,acknowledgedRevision,acknowledgedAt}. Connectivity = online, stale, offline or unknown per existing heartbeat configuration. Sync = unsupported for legacy devices without revision support, unknown for missing or impossible acknowledgements, behind for a lower acknowledged revision and current for an exact match. Compare only authenticated acknowledgements in the same controller generation. Last acknowledged revision may remain current while offline. Never infer delivery from connectivity. No controller commands in this contract.
