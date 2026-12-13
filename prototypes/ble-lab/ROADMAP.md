# Phase 2 roadmap

1. **Implemented in software.** Standalone foreground peripheral, synthetic protocol, simulated bus tests and lab procedures.
2. **Pending lab evidence.** Run the iPhone checklist, repeat on Android, measure Pi Zero 2 W memory and CPU use, and record behavior on disconnect, timeout and restart. Require repeatable replies, rejected invalid inputs, successful cleanup and zero effects outside this process.
3. **Deferred design work.** Require separate approval, a licensing decision and security review before expanding scope.

| Deferred requirement | Question for a future phase |
|---|---|
| Hardware-independent controller API | What portable operations, lifecycle events, error semantics and versioning are needed? |
| ESP32 and alternative controllers | Which stacks meet the same test vectors, resource limits and support lifecycle? |
| Production hardware security evaluation | What boot integrity, protected storage, update and physical security guarantees are required? |
| Native smartphone biometric authentication | How should platform-local user verification handle fallback, accessibility and recovery? |
| Microsoft Entra ID integration | Which tenant, identity mapping and deprovisioning policies apply? |
| Secure credential lifecycle management | How should issuance, expiration, revocation, replacement and offline policy be governed? |

None of these six requirements is implemented. The wire test must never become a credential format by convention.
