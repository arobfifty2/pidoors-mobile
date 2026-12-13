# PiDoors Mobile · M4 simulation

Explore a fictional credential, three virtual doors and five example events without Bluetooth, a server or a physical reader. The simulation never makes access decisions. The separate M3 diagnostic remains available in **Settings → BLE diagnostics**.

![Home, Credential and Activity rendered on the web using sample records](preview-m4.png)

See [M4 milestones and acceptance tests](MILESTONES.md). For a personal iPhone use the [Intel runner and USB signing guide](IOS-SIDELOAD.md). The home screen icon is named **PiDoors Sim** to distinguish this build from M3.

## What you need

- For optional diagnostics only, a physical Bluetooth LE phone and the isolated [PR #2 diagnostic peripheral](https://github.com/arobfifty2/pidoors-mobile/tree/5a9b4e23fe4e99635d0e955c52fa19278fe357b6/prototypes/ble-lab). The peripheral is on a separate branch. Do not run the PiDoors installer. Do not attach door hardware or connect production services.
- Node 22.24.0 and npm 10.9.9 were used locally. Use a supported Node 22 LTS patch at least 22.13 with npm and Git. Dependencies are locked, including Expo SDK 58, React Native 0.88.2, React 19.3.0, react-native-ble-plx 3.5.1, safe-area-context, SVG and expo-dev-client.
- [The BLE library requires native code](https://github.com/dotintent/react-native-ble-plx). Expo Go and a web browser cannot exercise this adapter. Native SDK and phone compatibility still need a real build. Use a unique app identifier you control if the sample identifier in app.json is unavailable. Keep the same identifier for later builds.

## Windows to personal iPhone

For personal lab testing use the [unsigned iOS release and Windows sideloading guide](IOS-SIDELOAD.md). It runs without Metro. Skip the EAS steps below for this route.

### Optional signed EAS builds with Apple membership

For a future signed build, use Expo's EAS cloud Build with ad hoc signing. Start with the lab profile for a self-contained app. Use development instead if you want to change JS frequently. Neither profile submits an app to the App Store.

[Apple membership](https://developer.apple.com/programs/enroll/) normally costs US$99 per year or the local equivalent. An authorized existing developer team may cover it. The [Expo Free plan](https://expo.dev/pricing) listed 15 iOS and 15 Android builds at review time. Check availability and current quotas before building. The free [Apple Personal Team](https://developer.apple.com/support/compare-memberships/) option needs Xcode on a Mac and provisioning expires after seven days. Borrowing a compatible Mac is the lower-cost supported option for occasional personal testing if available.

The following commands are for the operator. Cloud builds upload project source to Expo and require an Expo account. Signing involves Apple and the registered device. Confirm permission to upload this standalone code. Do not upload the full PiDoors repository, a private key or a credentials file. Use official prompts only. Keep the internal install link private.

### 1. Prepare an isolated app directory

From a local checkout of the M4 feature branch, copy only this directory to a new empty folder outside the PiDoors repository. In PowerShell open that folder, the one containing package.json.

```powershell
node --version
npm.cmd ci
npm.cmd test
npm.cmd run typecheck
git init
git add .
git status --short
```

Review the staged list. It should contain only this app, its preview, tests, lockfile and documentation. No secrets or node_modules. Use an existing Git author identity or configure one locally, then:

```powershell
git commit -m "Prepare isolated M4 lab build"
npx.cmd --yes eas-cli@latest login
npx.cmd --yes eas-cli@latest init
npx.cmd --yes eas-cli@latest device:create
```

Create a dedicated Expo project during init. Keep the generated project ID in your local app.json. If your Apple team already uses the sample bundle ID for another app, edit expo.ios.bundleIdentifier before building. Never reuse another project's signing identity.

### 2. Register and build

1. Choose the website registration option for your Apple team. Open the resulting QR link in Safari on the iPhone. Allow the device registration profile. In Settings open Profile Downloaded or General → VPN & Device Management and install the specific Expo registration profile. Return to Safari to confirm completion. Verify your device appears in `npx.cmd --yes eas-cli@latest device:list`.
2. Choose **one** profile. For a standalone build that does not require the PC after installation:

```powershell
npx.cmd --yes eas-cli@latest build --platform ios --profile lab
```

For a development client with live JavaScript from Windows, use this **instead**:

```powershell
npx.cmd --yes eas-cli@latest build --platform ios --profile development
```

3. Follow the Apple sign-in and two-factor prompts in the official CLI. Select the correct team. Allow EAS to manage the requested signing assets if appropriate for that team. Include the registered iPhone in the ad hoc provisioning profile. Never revoke shared certificates to make room without checking with the team.
4. After the build succeeds, open the Expo build page on the registered iPhone, tap Install and confirm. If iOS asks, enable Settings → Privacy & Security → Developer Mode, restart, unlock and confirm. If installation fails, verify the device was included when the build was signed. A newly added device needs a new or re-signed build.
5. **Development profile only:** keep the phone and PC on the same trusted Wi-Fi, allow local network access when prompted, run `npm.cmd start -- --lan` in the app directory and open the Metro QR link with the iPhone camera. Keep Metro running. The lab profile opens directly without Metro.

References: [Expo device registration and build](https://docs.expo.dev/tutorial/eas/ios-development-build-for-devices/), [internal distribution](https://docs.expo.dev/build/internal-distribution/), [Developer Mode](https://docs.expo.dev/guides/ios-developer-mode/).

### Optional free route with access to a Mac

Use a compatible Mac with Xcode, CocoaPods and Node. Copy the standalone project, run npm ci, then npx expo prebuild --platform ios. Open the generated ios/*.xcworkspace in Xcode. Choose your Apple Account's Personal Team under Signing & Capabilities, automatic signing, a unique identifier and the paired iPhone as the run destination. Enable Developer Mode if required. Start npx expo start --dev-client on the Mac and run the app from Xcode. Renew personal provisioning when it expires. This route does not use EAS cloud signing.

### Android

Use the same isolated source and Expo setup. No Apple membership or iOS device registration is required. Run `npx.cmd --yes eas-cli@latest build --platform android --profile lab` and install the [internal APK](https://docs.expo.dev/build-reference/apk/) on an authorized test phone. Grant Nearby devices on Android 12+ or the legacy scan location permission on earlier versions. Some older phones also require system location services. The app does not derive location. Restore the installer permission after testing.

## Phone validation

1. Disconnect nRF Connect. Start a fresh session in the PR #2 lab folder on the isolated peripheral with `python3 ble_lab.py --adapter hci0 --seconds 300`. Wait for the advertising log. A fresh session matters because replies persist across connections.
2. Open PiDoors Sim → Settings → BLE diagnostics and tap **Scan for devices**. Allow Bluetooth. Only devices advertising service `7ae40001-b6ec-4afb-95ce-a287f25e9e35` are requested. Select **PD-Lab → Connect**. A missing broadcast name may appear as Lab peripheral. Test one known peripheral at a time.
3. Check **Connected** and the initial **READY** result. Tap **HELLO** and expect **WORLD**. Tap **PING** and expect **PONG**. Tap **Read** and expect PONG again. A check mark means the app received a recognized read or the expected reply. The protocol has no transaction identifier. A matching value alone does not establish who wrote it.
4. Tap **Disconnect**, rescan and reconnect within the same session. Expect the last value. To exercise recovery, let a short peripheral session expire. The app attempts two reconnects after an unexpected drop, without repeating a write. If still offline, restart the lab process, then tap **Reconnect** or **Scan again**. A fresh peripheral session should return READY.
5. Backgrounding resets the local session. Return to the foreground, scan manually, then disconnect. Stop the peripheral with Ctrl+C. Stop Metro with Ctrl+C if used. Delete the test app when finished. Record versions and outcomes without identifiers or raw logs.

## Implementation and limits

- src/session.ts is a platform-neutral state machine. The adapter exposes discovery, connect, disconnect, typed reads and fixed writes. A new adapter must implement the same contract without assuming a Pi, Wiegand or BlueZ.
- src/native.ts provides the central role via BLE PLX, requests permissions on demand, verifies characteristic `7ae40002-b6ec-4afb-95ce-a287f25e9e35` and maps fixed Base64 values. src/Dashboard.tsx renders controls and the eight latest operations in memory.
- Scan lasts 12 seconds after initialization. Connection and exchange deadlines are 12 and 6 seconds respectively. The automatic recovery budget per manual connection is two retries after 1 and 2.5 seconds. Invalid replies or uncertain writes require manual recovery. The shared mailbox is public. Device names and signal readings are diagnostic hints only.
- Tests use a mock adapter. See [M3 evidence and M4 gaps](MILESTONES.md) and the [original diagnostic preview](preview.png).
- Review upstream license clarification and all dependency notices before derivative integration or distribution. This is an independent lab prototype. No existing service or access-control policy has changed.
