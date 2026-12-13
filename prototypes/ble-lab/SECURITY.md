# Lab boundary and future threat model

This service is intentionally public to peers that can reach it. It does not require pairing, encryption, authentication or authorization. It makes no assertion about device identity, user presence or distance. A successful exchange is only a transport test.

Use a short supervised session in an isolated lab. Run as an ordinary account with the local permissions required by BlueZ. Only use the fixed synthetic messages. Never give this process production configuration, database access, a key store, GPIO, Wiegand or relay interfaces. Do not bridge replies to actions. A Bluetooth name, UUID, signal level or link alone cannot establish trust.

## Threats and residual risk

| Boundary | Concern today | Requirement for a separate future review |
|---|---|---|
| Phone ↔ radio | Observers can identify the service. Any nearby peer could imitate or replay the public messages. | Define peer and user identity, privacy, freshness and authenticated transport requirements. |
| Multiple clients | Readers share one reply. Other writers can change it. | Specify per-session isolation, concurrency limits and state expiration. |
| Radio ↔ host | Busy peers can consume airtime and host resources. The allowlist bounds application state, not radio traffic. | Measure resource use and define availability limits, recovery and monitoring. |
| OS and D-Bus | Local process access and diagnostics depend on system policy. | Review least privilege, updates, log retention and platform isolation. |
| Future mobile and controller identities | Device loss, compromised software, stale permissions and extracted keys are out of scope here. | Evaluate hardware trust, protected storage, biometric user verification, revocation and recovery before any credential design. |

Stop on unexpected data, service interference, leaked identifiers or permissions beyond the lab scope. Preserve only sanitized test evidence. This prototype has no production approval. Production decisions require a separate threat model, independent review and explicit authorization.
