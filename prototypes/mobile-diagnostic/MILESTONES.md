# PiDoors Mobile milestones

## M3 · iOS proof of concept complete

[Run 3](https://github.com/arobfifty2/pidoors-mobile/actions/runs/49141220783) on [M3](https://github.com/arobfifty2/pidoors-mobile/pull/4) compiled the ARM64 Release app on macos-26-intel and uploaded the unsigned IPA in 12m 49s. The operator reported a successful download, free-account Sideloadly installation, launch on iOS 26.6.2, BLE discovery, connection, characteristic communication and HELLO/WORLD and PING/PONG. Three samples of 105, 115 and 127 ms averaged 115.7 ms. They do not establish a performance guarantee.

Still open for reliability testing are long sessions, resource growth, repeated reconnects, permission recovery, interruptions, background transitions and the signing refresh cycle. Test Android independently when hardware is available. Android device testing does not gate iOS development.

## M4.1 and M4.2 · independent simulation

The application injects a read-only Management interface and a separate diagnostic screen into Mobile. The in-memory fixture returns copies of sample records. Times belong to one fictional day. Door rows expand for information only. History contains prewritten examples, with no authorization engine or persistent audit log. The native adapter and session are constructed inside Diagnostics on entry and disposed on exit. The only BLE operations are the original diagnostic protocol. No management or credential object is passed to it.

### Repeatable checks

From this directory run npm ci, npm test, npm run typecheck and npx expo-doctor. Use an isolated phone or an offline web renderer with a mock adapter for the following checks.

1. Start on Home. Confirm the simulation badge, Alex Morgan card, three doors, two recent entries and no Bluetooth prompt. Expand Main entrance to see Common areas. Collapse it.
2. Select the card. Check Harbor Studio, Team members and Active. Return Home and choose View all. Expect five records. Granted shows four and Denied shows only Research lab. All restores five.
3. Toggle Dark in Settings and visit each tab. Check legibility at narrow widths, safe area clearance and the persistent simulation label. Return to Light. Restarting resets appearance.
4. Only in an isolated lab or with mocks, open Settings → BLE diagnostics. This is the original light dashboard. Use a fresh diagnostic peripheral. Check READY, HELLO/WORLD, PING/PONG and recovery cancellation. Exit via Settings. Check that activity and credential data never change. Reopening must start a clean diagnostic session.
5. Check the new IPA independently on iOS with Metro stopped. Verify both app icons remain available. Test VoiceOver, large text, Bluetooth denial and returning from background. Record phone model, OS, commit, outcome and regressions without personal data.

The M4 web preview uses simulated data. Native M4 packaging, device rendering and BLE regression on a physical phone remain pending.

## Next evaluation · Face ID

Plan a separate optional experiment with the [Expo local authentication module](https://docs.expo.dev/versions/latest/sdk/local-authentication/). Check SDK compatibility and review the permission text for NSFaceIDUsageDescription before a new native build. Model available, unsupported, unenrolled, denied, cancelled, locked out, interrupted and successful prompts. Test with a fake provider first and then a consenting operator on an isolated iPhone. Require explicit biometric-only evaluation without silent passcode fallback. Discard the local result on background or exit. Never collect biometric data, bind the result to a credential, send it over BLE or interpret it as access authorization. No biometric module or permission is added here.

## Gates

Keep all identities synthetic. No real enrollment, secrets, management endpoints, physical outputs or production connectivity. Obtain independent security and privacy review before authentication or integration. The [upstream README](https://github.com/sybethiesant/pidoors/blob/a877d70cea0890e5ccc0ec52279a699d9375c472/README.md#license) describes permission for use, modification and distribution. Confirm the applicable terms, scope, branding, asset rights, attribution and third-party notices in writing before derivative integration or distribution. Do not infer an SPDX license.
