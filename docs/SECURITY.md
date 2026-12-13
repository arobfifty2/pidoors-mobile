# Security boundaries and future review

## Current diagnostic

Treat the service as public. It does not require pairing, encryption, authentication or authorization. A nearby peer may read the last reply or replace it with another allowed reply. The two message pairs reveal no protected information and must never cause an access decision. A successful exchange demonstrates transport only.

Use an isolated test environment, short supervised sessions, a single foreground tester and synthetic input. Keep the process separate from all access-control services. Never provide database credentials, GPIO devices, controller keys, hardware outputs or real identities. On unexpected interference, stop the diagnostic and preserve sanitized counters only.

## Future threat model

These are design requirements for later approval. The diagnostic implements none of the credential controls below.

| Risk | Proposed requirement | Acceptance evidence |
|---|---|---|
| Imitated peripheral or phone | Authenticate both endpoints using an independently reviewed protocol. Treat BLE name, address, UUID and RSSI as discovery hints only. | Wrong peer, wrong scope and unknown issuer rejected in synthetic fixtures. |
| Stale or duplicated messages | Require fresh, single-use challenges bound to the session, controller, protocol version and intended operation. Expire outstanding state and reject duplicates across concurrent requests. | Reused, expired, reordered and cross-session test proofs produce no positive result. |
| Relayed interaction | A fresh exchange alone cannot establish physical distance. Require deliberate user intent and a separate proximity-risk review. | Document unacceptable use cases before considering hands-free operation. |
| Lost phone or compromised client | Device-bound, non-exportable keys where supported. No reusable secrets in JavaScript, plaintext preferences or logs. | Test loss, reinstall, backup restore, enrollment changes and recovery. |
| Stale policy or disabled account | Central policy authority, explicit expiry, revocation status and trusted time. Online-only simulation by default. | Unavailable authority, stale state, clock uncertainty or revocation cannot produce a grant. |
| Compromised controller | Separate controller identity, limited service permissions, protected provisioning, authenticated updates and recovery. | Review Linux, MCU and commercial device trust boundaries independently. |
| Flooding or unreliable transport | Bounded input, queues and retries. Cancel obsolete work. Limit telemetry and bound retention. | Measure memory, latency, battery and recovery under synthetic load. |
| Tracking or data leakage | No stable personal identifiers in advertisements. Minimize event fields and retention. | Inspect sanitized logs, analytics and crash reports for sensitive fields. |

## Storage and native biometric verification

- **iOS:** evaluate Keychain and Secure Enclave-backed keys where supported. Use [LocalAuthentication and Keychain access controls](https://developer.apple.com/documentation/localauthentication/accessing-keychain-items-with-face-id-or-touch-id) to gate sensitive key use.
- **Android:** evaluate [Android Keystore](https://developer.android.com/privacy-and-security/keystore), hardware-backed protection where available and BiometricPrompt. Define enrollment invalidation and fallback requirements for each supported device class.
- **React Native:** isolate key operations in platform-native components. Return only operation results or opaque handles across the bridge. [Async Storage is unencrypted](https://reactnative.dev/docs/security). Never store credential material there. Keep biometric templates under OS control. A local biometric success does not confer server authorization.
- **Controllers:** evaluate TPM or secure-element support, secure boot, signed updates, debug restrictions, rollback protection and decommissioning per platform. Do not assume a Pi, ESP32-S3 and a commercial panel offer equivalent protection.

## Production hardware, offline operation and emergency egress

Production deployment is outside Phase 2. Before considering any hardware, record the following independent acceptance decisions.

- **Hardware trust:** evaluate physical exposure, debug interfaces, signed firmware, device identity, key protection, supplier support and secure replacement. Reject unsupported devices.
- **Reliability:** define service availability, power interruption and restart recovery targets. Evaluate watchdog behavior, clock drift, storage wear, interrupted updates, bounded queues, event reconciliation and recovery from management outages with simulated devices first.
- **Offline operation:** preserve existing legacy behavior. New mobile evaluations stay online-only until a separately reviewed policy defines signed policy freshness, maximum offline duration, revocation delay, time uncertainty, recovery and audit reconciliation. Test stale or corrupt data without physical hardware.
- **Emergency egress:** evaluate exit safety independently of entry authorization. A denied or unavailable electronic decision must never be treated as an instruction to impede emergency exit. Require qualified life-safety review of site-specific power loss, communications loss, emergency systems, accessibility and applicable local requirements. Document acceptance by the responsible authority before production consideration. Simulation cannot certify compliance.

## Credential lifecycle and management API

Propose explicit states for pending enrollment, active, suspended, expired, revoked and replaced. Require independent confirmation of device binding, rapid lost-device suspension, audited recovery and replacement with a new key. Define who can issue or revoke credentials and how quickly revocation takes effect. Microsoft Entra ID and group-based access are future requirements. Map tenant-scoped group object IDs to explicitly approved PiDoors access groups in the management service. Use stable identity IDs rather than display names. Define nested-group handling, incomplete membership responses, synchronization freshness, removal and tenant isolation. Missing or stale membership must not produce a new grant. Keep directory tokens and group resolution off controllers. A directory login alone cannot establish device possession or policy eligibility.

Require strict TLS certificate-chain and server identity verification without downgrade. Use verified HTTPS and independently provisioned client identity for management traffic. Keep trust anchors separate from application secrets. Preserve certificate-chain and hostname verification, including strict X.509 checks. No automatic trust bootstrap, plaintext retry or shared controller database account. Scope all data to the enrolled device and tenant. Do not accept identity claims from a phone or adapter without independent validation.

Protocol selection, key rotation, expiry, replay-state persistence, biometric fallback, offline allowances and audit retention require a separate review. Consult [NIST's authentication guidance](https://pages.nist.gov/800-63-4/sp800-63b.html) and [TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446) during design. This proposal makes no compliance claim.
