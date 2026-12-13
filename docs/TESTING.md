# Evidence and proposed validation plan

## What is known

| Evidence | What it establishes | Remaining limits |
|---|---|---|
| [PR #1 lab record](https://github.com/arobfifty2/pidoors-mobile/blob/4f671c48bbba0e9b44a85cf767e6e656cb14bc45/docs/controller-tls-lab-results.md) | Operator reported Debian 13 management services and Pi Zero 2 W on Raspberry Pi OS 13 ARM32 with PiDoors 0.4.11. TLS verification, registration and cache synchronization succeeded. Twelve original regression tests passed on ARM. | Separate TLS work. No BLE behavior follows from this result. |
| Latest operator report | iPhone discovered a custom service, connected and exchanged HELLO/WORLD in nRF Connect. | The exact diagnostic commit and UUIDs were not supplied. Do not claim that the complete draft was verified. |
| [Draft PR #2](https://github.com/arobfifty2/pidoors-mobile/pull/2) | All 11 offline tests passed again under Python 3.13.5 on Windows with dbus-next 0.2.3. Additional in-memory checks passed for 100 alternating exchanges and 20 fake-bus registration/cleanup cycles. | The cycles simulate application lifecycle, not phone reconnection. On-device PING/PONG, rejection, cleanup, recovery, performance and Android interoperability are pending. |

## PR #2 review findings

All 11 files matched the GitHub blobs at [5a9b4e23](https://github.com/arobfifty2/pidoors-mobile/tree/5a9b4e23fe4e99635d0e955c52fa19278fe357b6/prototypes/ble-lab). Retain that implementation. The message table is platform-independent. D-Bus registration, bounded manager calls and reverse cleanup are confined to the Linux adapter. No PiDoors imports, SQL, credential or hardware-output dependency was found.

The reply is shared across peers. A second writer can change it before a read. The session timer begins after registration and does not reset on activity. Individual registration and cleanup calls have separate ten-second limits. There is no automatic bus reconnection or resource monitor. Treat these as diagnostic limits. Measure externally and use one phone at a time.

## Isolated Pi Zero 2 W setup

Use a dedicated Raspberry Pi OS 13 ARM32 test image with BlueZ already operational. No production credentials, GPIO peripherals, live services or physical doors. These are operator instructions only. Use a local, trusted checkout containing the pinned PR #2 commit. The documentation branch does not include that prototype. Do not run the PiDoors installer or change system-wide Bluetooth permissions.

On the isolated Pi, from the local repository root, use Bash. Provision prerequisites from an approved package source or prebuilt lab image. Skip the install line when already provisioned. Run the diagnostic as an ordinary account.

```bash
sudo apt install git bluez python3-dbus-next sysstat
REV=5a9b4e23fe4e99635d0e955c52fa19278fe357b6
git cat-file -e "$REV^{commit}" || exit 1
LAB=$(mktemp -d)
git archive "$REV" prototypes/ble-lab | tar -x -C "$LAB"
cd "$LAB/prototypes/ble-lab" || exit 1
dpkg --print-architecture
/usr/bin/python3 --version
dpkg-query -W bluez python3-dbus-next sysstat
systemctl is-active bluetooth
bluetoothctl show
/usr/bin/python3 -m unittest discover -s tests -v
```

Require the intended ARM32 image, powered LE adapter, active BlueZ and 11 passing tests. Stop on failure. Do not include adapter addresses in reports. Use the actual adapter path if different from hci0. If the pinned revision is missing, obtain the approved snapshot separately before proceeding.

## Automated checks after approval

Use the reviewed PR #2 revision in an isolated checkout. From prototypes/ble-lab, with its Python dependency available, run:

```sh
python3 -m unittest discover -s tests -v
python3 ble_lab.py --help
```

No adapter or real D-Bus connection is needed for these checks. Propose a Linux Python 3.13 CI job with simulated dependencies and no device, production network or secret access. Retain the Windows run for portability. Report ARM32 evidence separately.

| Layer | Test coverage and planned extensions |
|---|---|
| Byte contract | Keep exact byte vectors, read offsets, unknown values, length limits, restart and unchanged state after errors. Add one data fixture shared by Linux, MCU and mobile runners. |
| BlueZ boundary | Keep ObjectManager discovery, D-Bus signatures, partial registration, release, timeout and cleanup failures. Add adapter loss, bus disconnect, stale callbacks and repeated start/stop using fakes. |
| Client state | Simulate denied permission, radio off, failed discovery, disconnect while writing and duplicate callbacks. Assert one outstanding operation per connection and bounded retries. |
| Future API | Use a fake service, clock and test CA. Cover identity mismatch, expired certificates, wrong scope, duplicate events, stale configuration, timeouts and incompatible versions. Verify no SQL dependency. |
| Future identity and policy | Separately test freshness, revoked devices, uncertain time, policy expiry and group/schedule parity with synthetic fixtures. Use a recording fake exclusively. |

## Manual iPhone checklist for an approved isolated lab

Start the foreground session and wait for the advertising message.

```bash
/usr/bin/python3 ble_lab.py --adapter hci0 --seconds 300
```


Record the commit, OS, BlueZ, Python and client versions. Confirm no physical door equipment or live access-control services are attached. Start only the foreground diagnostic under an ordinary account. The existing [prototype guide](https://github.com/arobfifty2/pidoors-mobile/blob/5a9b4e23fe4e99635d0e955c52fa19278fe357b6/prototypes/ble-lab/README.md) describes dependencies and cleanup.

1. Scan with nRF Connect. Select PD-Lab and verify the [service and characteristic UUIDs](ARCHITECTURE.md). Explicitly read READY on a fresh session.
2. Use write **with response**. Send exact ASCII with no newline. Read explicitly after each write.

| Input | Hex input | Expected result |
|---|---|---|
| HELLO | 48 45 4C 4C 4F | WORLD |
| PING | 50 49 4E 47 | PONG |
| NOPE | 4E 4F 50 45 | Rejected, still PONG |
| BAD | 42 41 44 | Rejected, still PONG |

3. Disconnect and reconnect within the same process. Confirm the last value persists. Repeat with a fresh process and confirm READY.
4. Test Ctrl+C and session expiry separately. Verify the log summary, absence of fresh advertisements and successful re-registration. A cached scanner entry is insufficient evidence.
5. Repeat with an Android reference client before assessing React Native. Record failures and client-specific error presentation. Do not log personal device IDs.

## Reconnection, shutdown and automatic timeout

1. After PING/PONG, disconnect the phone without stopping the process. Within the same 300-second session rescan, reconnect, rediscover and read PONG. Send HELLO and read WORLD. Repeat for 20 cycles across sessions, accounting for the reset on each new process. Log failures and elapsed reconnect time.
2. Interrupt a read by disconnecting the test phone. Reconnect manually, rediscover and read the current value before submitting a fresh request. A failed write may have completed. Do not assume it is safe to replay.
3. Press Ctrl+C. Check the final counters and confirm the advertiser disappears from a fresh scan. Start a new session with the command below. Read READY and leave it running without input.

```bash
time /usr/bin/python3 ble_lab.py --adapter hci0 --seconds 30
echo "exit status $?"
```

Expect Session expired about 30 seconds after successful registration, then Stopped and status 0. Total process time includes registration and cleanup. Confirm the next launch registers successfully. Test bus loss only with fakes until separately approved. If BlueZ becomes unavailable, end the process, confirm the adapter is ready and restart the diagnostic manually.

## Recovery and resource measurement

Current behavior is a bounded foreground session with manual restart. Do not assume automatic recovery. Proposed client states are idle, scanning, connecting, discovering, ready and stopped. A disconnect invalidates pending callbacks and cached characteristics. Rediscover before another operation. Never automatically resend the preceding write. A new connection does not reset server state.

For a first recovery experiment, try delays of 1, 2 and 4 seconds with jitter, then require explicit retry. Stop immediately on cancellation, denied permission or session expiry. Release registered objects in reverse order. Never power-cycle the adapter or restart shared system services automatically. Test loss with simulated events before any lab exercise.

Measure the exact PID using [pidstat](https://manpages.debian.org/trixie/sysstat/pidstat.1.en.html). Run the following block twice in the same shell. Set MODE to idle for the first run and active for the second. Leave the phone disconnected during idle. During active runs alternate HELLO and PING with explicit reads. Record completed counts. Never extend a session by disabling the time limit.

```bash
MODE=idle
RUN=$(mktemp -d "$LAB/$MODE.XXXXXX")
/usr/bin/python3 ble_lab.py --adapter hci0 --seconds 300 >"$RUN/session.log" 2>&1 &
PID=$!
echo "PID=$PID logs=$RUN"
LC_ALL=C pidstat -u -r -p "$PID" 5 60 >"$RUN/resources.txt" &
MON=$!
sleep 2
cat "$RUN/session.log"
wait "$PID"; STATUS=$?
wait "$MON"
echo "diagnostic exit status $STATUS"
tail -n 5 "$RUN/session.log"
tail -n 8 "$RUN/resources.txt"
```

Wait for advertising before exchanging data. If startup is delayed, inspect the log again. Reject incomplete runs. Compare mean and peak %CPU, initial/peak/final RSS in KiB and the RSS trend after warm-up. Record sample count and CPU normalization. A single five-minute run cannot establish long-term stability. Keep raw logs local and retain only sanitized summaries. Remove the disposable lab copy through the lab's usual cleanup process after confirming the diagnostic and sampler exited. No boot task is created.

Extended measurement protocol:

- Record an idle baseline and a five-minute advertising session. Sample CPU and resident memory every five seconds. For extended testing add descriptor counts from /proc/PID/fd, disconnect observations and error counts separately.
- Over bounded sessions collect 100 alternating successful exchanges and 20 disconnect/reconnect cycles. Record median and p95 write-to-read latency, reconnect time, failed attempts and duplicate registrations. Repeat with a second run to detect drift.
- For ESP32-S3 substitute free heap, minimum free heap, task stack headroom, resets and power measurements. On phones record battery impact and permission behavior.
- Proposed functional gate: correct replies for every acknowledged test vector, no state change on rejected writes, no stale registrations and no unbounded resource growth. Set numeric CPU, memory, latency and power budgets from measured baselines before adoption.

## Preservation and future acceptance

Before any approved integration, add synthetic Wiegand regression fixtures and preserve PN532/MFRC522 module interfaces with simulated buses. Test existing schedules, offline cache behavior and strict TLS failure handling in isolation. For future Entra ID group mapping include missing, stale, removed and cross-tenant memberships. Exercise simulated outages, recovery and emergency exit independence. See the [production review gate](SECURITY.md). These tests cannot establish hardware safety.

Record revision, test fixture, expected and observed behavior, sample counts, anomalies, cleanup and reviewer. Retain aggregates only. Any unexpected effect outside the diagnostic stops the exercise.
