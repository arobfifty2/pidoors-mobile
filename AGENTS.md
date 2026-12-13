# PiDoors Mobile contributor guidance

**Phase 2 architecture approved · 13 December 2026.** This guidance is under review. It does not authorize implementation, deployment or hardware testing.

## Repository baseline

- [develop at a877d70](https://github.com/arobfifty2/pidoors-mobile/tree/a877d70cea0890e5ccc0ec52279a699d9375c472) and main matched upstream PiDoors 0.4.11 at review time. Treat unmerged behavior as branch-specific.
- [PR #1](https://github.com/arobfifty2/pidoors-mobile/pull/1) was open, non-draft and unmerged into develop at `4f671c48`. Its lab evidence covers the existing controller upgrade, CA migration, verified MariaDB connection, registration and synchronization. Do not merge it or assume its changes exist on develop.
- [PR #2](https://github.com/arobfifty2/pidoors-mobile/pull/2) was an open draft targeting develop at `5a9b4e23`. Its standalone diagnostic lives under `prototypes/ble-lab/`. Follow its local guidance when working there. Review that code before proposing another peripheral.

## Working rules

1. Review [architecture](docs/ARCHITECTURE.md), [scope and milestones](docs/ROADMAP.md), [security](docs/SECURITY.md) and [test evidence](docs/TESTING.md) first. State which branch and revision are being assessed.
2. Keep the diagnostic independent. Use fixed public test bytes. No database, identity provider, real credentials, authorization, Wiegand, GPIO, hardware outputs or access-control service integration. Never turn diagnostic messages into commands.
3. Preserve existing PiDoors contracts, strict TLS verification, Wiegand behavior, NFC reader modules and their supported interfaces, card behavior, scheduling, synchronization and configuration. Changes to them require an independently approved design, tests and rollback plan. Never base BLE work on the unmerged TLS branch by accident.
4. Use only synthetic credentials, temporary fixtures and simulated doors in isolated tests. Use only the fixed public messages for BLE diagnostics. A request for design or code review does not authorize radio use, infrastructure access, installation, service restarts, production hardware tests, merging or deployment.
5. Hardware independence is mandatory. Raspberry Pi is the initial target. Keep BlueZ, GPIO, Wiegand and all platform types inside adapters. Any protocol proposal must include versioning, byte-level examples, errors, timeouts, compatibility and test vectors. Review security-sensitive designs independently before implementation.
6. Keep commits focused and reviewable. Do not include keys, credentials, addresses of individual devices, captured payloads or raw logs. Record the command, environment, result and remaining gaps. Distinguish operator reports, source review and reproduced tests.

## Integration and distribution gate

The [upstream README at the reviewed revision](https://github.com/sybethiesant/pidoors/blob/a877d70cea0890e5ccc0ec52279a699d9375c472/README.md#license) explicitly permits free use, modification and distribution. Neither the upstream nor fork baseline contained a standalone license file or a named standard license. No specific SPDX license should be inferred from the badge.

Before derivative integration or redistribution, ask the maintainer to confirm applicable terms, covered code and assets, attribution and notice requirements. Inventory third-party and bundled components separately, including mobile libraries and controller SDKs. Record the response and review outcome. Require documented licensing clarification and approval before derivative integration or distribution. Pending clarification, restrict work to planning and independently authored, isolated diagnostics. This proposal assigns no license.
