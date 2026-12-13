# PiDoors Mobile architecture proposal

**Approved direction:** retain the independent diagnostic in [draft PR #2](https://github.com/arobfifty2/pidoors-mobile/pull/2). Use its public message vectors as the first portability test. Reserve a separate protocol and separate approval for identity and policy work.

Hardware independence is mandatory. The first test target is Raspberry Pi Zero 2 W. No portable protocol, mobile client or management contract may depend on a Pi, Linux, BlueZ or a specific reader bus. ESP32-S3, other Linux boards and compatible commercial controllers are future targets.

## Current system and boundaries

PiDoors 0.4.11 uses a React administration UI, PHP API and MariaDB. The [Python daemon](https://github.com/arobfifty2/pidoors-mobile/blob/a877d70cea0890e5ccc0ec52279a699d9375c472/pidoors/pidoors.py) connects to the database and maintains a local cache. Its existing reader processing, groups, schedules, holidays, synchronization and event history are compatibility requirements. [PR #1](https://github.com/arobfifty2/pidoors-mobile/pull/1) improves TLS on that path. It does not replace the database interface. Neither open PR is part of develop.

Preserve the existing Wiegand path and NFC modules, configuration and interfaces. The [baseline README](https://github.com/sybethiesant/pidoors/blob/a877d70cea0890e5ccc0ec52279a699d9375c472/README.md) describes the PN532 and MFRC522 modules as not yet integrated with the main daemon. Do not claim end-to-end NFC support without separate validation. Neither reader type is a prerequisite for BLE.

### Phase 2 only

```text
Phone central                 Peripheral adapter             In-memory diagnostic
nRF Connect    <-- GATT -->   BlueZ / D-Bus on Linux  <-->   fixed byte table
                              later NimBLE or vendor SDK
```

The phone writes with response and then explicitly reads. The write acknowledgement is not the reply. One volatile value is shared across connections until process exit. There is no persistence, peer identity, downstream action, web call or service dependency beyond local BlueZ and its system bus. Use one tester at a time.

| Contract | Existing diagnostic |
|---|---|
| Service | `7ae40001-b6ec-4afb-95ce-a287f25e9e35` |
| Characteristic | `7ae40002-b6ec-4afb-95ce-a287f25e9e35` |
| Initial read | READY |
| Accepted writes | HELLO → WORLD and PING → PONG, exact ASCII, no terminator |
| Rejection | Unsupported data, write modes and nonzero write offsets leave state unchanged |
| Lifetime | Five-minute default, bounded to 1–900 seconds. Process restart resets READY. |

Keep the advertised name and adapter path out of the wire contract. The [reference implementation](https://github.com/arobfifty2/pidoors-mobile/tree/5a9b4e23fe4e99635d0e955c52fa19278fe357b6/prototypes/ble-lab) provides the byte semantics. Other languages can implement the same contract without Python.

### Future logical separation

These are proposed boundaries. Only the first two rows participate in the diagnostic.

| Component | Input and output | Boundary |
|---|---|---|
| BLE transport | Platform callbacks ↔ bounded bytes, session events, errors | Owns radio lifecycle, timeouts and data framing. No identity or policy decisions. |
| Diagnostic | Fixed bytes ↔ fixed reply | Ends here. Never emits an identity or policy event. |
| Credential authentication | Separate versioned proof exchange → verified subject reference or typed failure | Checks authenticity, freshness and intended audience. Cannot grant access. |
| Authorization | Verified subject, controller scope, policy revision and time → decision with reason and expiry | Applies centrally managed policy. Cannot write hardware. |
| Controller API client | Typed management requests ↔ service responses | Handles controller identity, retries and synchronization. No SQL or vendor SDK outside this boundary. |
| Hardware interface | Device capabilities and simulated outcomes | A recording fake is the only proposed initial adapter. Physical interfaces require a separate specification and approval. |
| Telemetry | Bounded, sanitized counters and outcomes | Never records proofs, raw messages or reusable identifiers. |

A future credential exchange must use distinct service identifiers and a distinct parser. No diagnostic callback may invoke authentication, authorization or a hardware interface. Wiegand, if retained, is an optional legacy adapter and never the mobile identity model.

## Proposed controller API v1

This is a preliminary contract for future simulation. The management service owns database access and enforces controller scope. A controller initiates outbound HTTPS to a stable service endpoint. Use a provisioned trust anchor, verified server identity and individual controller authentication. In the future API-only design a controller has no MariaDB account, admin browser session or inbound management listener requirement. Prefer a small JSON contract first. Consider another encoding only after measurement.

| Endpoint | Minimum request and response | Failure rule |
|---|---|---|
| POST /controller/v1/registrations | Approved device identity, supported versions and capabilities → opaque controller ID and negotiated features | Reject unknown identities and unsupported major versions. Registration cannot establish trust by itself. |
| PUT /controller/v1/health | Boot ID, sequence, software version and aggregate health → acknowledged sequence, suggested interval | Duplicate reports are harmless. Back off on loss. |
| GET /controller/v1/config | Last ETag → scoped configuration, revision and expiry or 304 | Validate schema and scope before atomic replacement. Never extend expired data on error. |
| POST /controller/v1/evaluations | Request ID, scoped resource reference and an independently verifiable authentication result → decision ID, outcome, policy revision and expiry | Revalidate the evidence server-side. Never trust a caller-supplied user ID or success boolean. No valid response means unavailable. |
| POST /controller/v1/events | Bounded batch of event IDs and sanitized results → acknowledged IDs | Deduplicate persisted IDs. Bound queue size and report losses. |

Bind scope to the authenticated controller, regardless of caller-supplied identifiers. Version major changes in the path. Ignore unknown optional fields, reject unknown required capabilities. Define size limits and timeouts in an OpenAPI proposal before coding. Use opaque correlation IDs. Reject reuse of a request ID with different content. A retry cannot extend a decision or create a new action. Reject stale responses after reconnect.

**Initial policy recommendation:** online-only simulated evaluations. Network loss, unknown time, stale policy and expired proofs produce an unavailable or denied result. No implicit fallback to SQL, a cached allow or legacy card identity. Existing PiDoors offline card behavior remains unchanged. Offline mobile support needs its own revocation and availability decision.

### Transition without replacing the working controller

1. Define schemas, a fake server and synthetic policy examples. No production data or live database.
2. After licensing and design approval, compare service results with expected legacy group, schedule and holiday behavior using synthetic fixtures. Record differences without acting on them.
3. Demonstrate registration, health, configuration and events using only the simulated API. Prove the client works with no SQL driver, secrets or database network route.
4. Propose a separate staged migration with explicit version compatibility and rollback. Keep the existing controller intact until independently accepted. The diagnostic never becomes a deployment mechanism.

## Platform choices

| Target | Adapter proposal | Evidence required |
|---|---|---|
| Raspberry Pi Zero 2 W and other Linux devices | Python asyncio, [BlueZ GATT](https://bluez.readthedocs.io/en/latest/gatt-api/) and [advertising](https://bluez.readthedocs.io/en/latest/advertising-api/) via dbus-next | Adapter support, D-Bus policy, register/release behavior, memory, CPU and coexistence |
| ESP32-S3 | [ESP-IDF NimBLE](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/bluetooth/nimble/index.html) with a small C/C++ state table | UUID byte order, bounded buffers, heap and stack headroom, reconnect and common vectors |
| Commercial controllers | Vendor-supported programmable GATT adapter or separately reviewed gateway | Confirm SDK rights, custom services, lifecycle callbacks, update support and isolation. Unsupported devices stay out of scope. |

Portability means matching observable behavior. Do not require Linux paths, D-Bus, Python, GPIO numbering, Wiegand bit formats or a MariaDB schema on every target.

## React Native evaluation

**Feasibility assessment:** React Native is a candidate for the next foreground diagnostic milestone once the phone baseline is repeatable. Retain nRF Connect as a reference client. No mobile project or dependency is proposed for installation now.

React Native and TypeScript could share screens, diagnostics, state transitions, input validation and test vectors. The current React web UI offers familiar tooling, but its DOM components and administrative session model do not transfer directly. Keep a small central-client interface for scan, connect, discover, write-with-response, read, cancel and disconnect. Serialize operations and discard callbacks from an earlier connection.

Evaluate [react-native-ble-plx](https://github.com/dotintent/react-native-ble-plx) in a native development build. It requires native code and is unavailable in Expo Go. Pin a tested React Native/library pair after checking current architecture support, licensing and maintenance. Use [native modules](https://reactnative.dev/docs/native-platform) where needed. Compare with direct Swift/Core Bluetooth and Kotlin/BluetoothGatt on the same two devices.

- **iOS:** [Core Bluetooth](https://developer.apple.com/documentation/corebluetooth/cbcentralmanager), usage description, permission denial, Bluetooth state changes, cancellation and app resume. Budget for macOS, Xcode, signing and a real phone.
- **Android:** Android SDK, Gradle and real devices. Test [runtime Bluetooth permissions](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions), OS version differences, callback ordering, vendor power management and reconnect.
- **Decision gate:** retain React Native if both platforms pass the same foreground vectors, recovery, privacy and resource checks without unsupported patches. Prefer native adapters or fully native clients if lifecycle correctness, security boundaries or maintainability suffer. Background operation and hands-free behavior are separate research items.

See [security boundaries](SECURITY.md), [acceptance tests](TESTING.md) and [milestones](ROADMAP.md).
