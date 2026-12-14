# Offline enrollment

The original M4 IPA remains on hold pending Firefox review. This branch does not authorize a build or installation. No new packages, storage, biometrics, management endpoints or access decisions.

1. From Settings → Simulation Lab select Start fresh enrollment and confirm. This clears the current in-memory scenario. Restarting or restoring Alex returns to the populated demonstration.
2. Pick a fictional invitation, review its group, then cancel or confirm. An expired invitation cannot issue a card. To exercise pending expiry choose Casey, switch to Settings → Simulation Lab and advance seven days. Return via Credential.
3. Confirm the card updates on both Home and Credential. Activity is a fixed sample day and is unrelated to the selected identity. The original BLE dashboard remains under Settings → BLE diagnostics. Do not use physical door equipment.

Run npm ci, npm test and npm run typecheck from this directory. Keep licensing clarification and independent review as integration and distribution gates.

## M4.4 · Simulation Lab

- Select Settings → Simulation Lab for all administrative actions. Suspend and reinstate a card. Confirm revocation to retire it permanently within the scenario. Only expired or revoked records can be replaced.
- One simulated day advances only on request. A card expires at the start of its 30th elapsed day even if suspended. Use Advance to expiration for that boundary. Time never reinstates a revoked card.
- Reissue opens a seven-day replacement invitation. Cancellation restores the old record without changing its status. Confirmation assigns a new sequence number. Credential lists previous cards. The separate Activity tab remains a fixed sample.
- Resetting the scenario, restoring Alex or restarting the app clears the entire in-memory timeline. No serial identifies a real person or usable credential.
