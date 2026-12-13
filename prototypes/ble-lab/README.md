# PD-Lab • standalone BLE message test

A Raspberry Pi advertises a custom Bluetooth Low Energy service. A phone writes one of two fixed ASCII messages and reads a fixed reply. A single volatile value is shared by all peers. The process has no PiDoors imports, credentials, device outputs, database, network API or background service.

**Status:** Software-only tests passed. This implementation has not been run on a Pi or connected to a phone. Earlier lab advertising and iPhone connectivity were separate experiments.

## Isolated installation

Use a disposable Raspberry Pi OS 13 image or isolated test Pi with no production peripherals, secrets or access-control services. Use only this directory. Do not run the repository installer. The target is a Pi Zero 2 W running 32-bit ARM and Python 3.13. Resource use on the Pi is unmeasured.

1. Install Debian packages with `sudo apt install bluez python3-dbus-next`. The [Debian package](https://packages.debian.org/trixie/python3-dbus-next) supplies the Python dependency. Alternatively use an isolated Python 3.13 venv with `python -m pip install -r requirements.txt` and keep the OS BlueZ service.
2. From this directory verify `systemctl is-active bluetooth`, `bluetoothctl show` and `/usr/bin/python3 -c "import dbus_next"`. Expect an already powered adapter with peripheral/LE advertising support. The program does not power it on or change pairing, discoverability or system bus policy. If the local account cannot register a service, stop and review the lab's D-Bus policy. Do not grant blanket privileges.
3. Run the tests below. Then start the foreground process as the lab user. Substitute the venv interpreter if applicable.

```sh
/usr/bin/python3 -m unittest discover -s tests -v
/usr/bin/python3 ble_lab.py --adapter hci0 --seconds 300
```

The default session is five minutes after registration. The supported range is 1–900 seconds. Look for the advertising log before scanning. If registration fails, check the adapter path, existing lab advertisements, peripheral support and D-Bus permissions. The program makes no persistent system changes.

## iPhone test with nRF Connect

Enable Bluetooth and allow nRF Connect Bluetooth access. Use the foreground scanner near the isolated Pi.

1. Scan for **PD-Lab**. Confirm service UUID `7ae40001-b6ec-4afb-95ce-a287f25e9e35` after connecting. The name can be missing or cached.
2. Discover characteristic `7ae40002-b6ec-4afb-95ce-a287f25e9e35`. Read it explicitly. A fresh session returns `READY`.
3. Choose **Write with response** and send the bytes below. After each write, tap **Read**. The write response acknowledges the operation. There is no notification or automatic reply display.

| ASCII input | Hex input | Expected read | Hex reply |
|---|---|---|---|
| Initial read | — | READY | 52 45 41 44 59 |
| PING | 50 49 4E 47 | PONG | 50 4F 4E 47 |
| HELLO | 48 45 4C 4C 4F | WORLD | 57 4F 52 4C 44 |
| NOPE | 4E 4F 50 45 | Write rejected, still WORLD | 57 4F 52 4C 44 |

Use UTF-8 text with no newline or the equivalent hex bytes. Never send identifiers, secrets or real credentials. Disconnect the phone when finished. Disconnecting alone does not clear the shared value.

## Logging and cleanup

Ctrl+C, SIGTERM or the deadline ends the session. The application attempts to unregister the advertisement before GATT, removes exported objects, then closes its bus connection. If BlueZ removes the advertisement it can also request release. No automatic reconnect is attempted. Check the final read/write/rejection counts and rescan to confirm the advertisement is gone. A cached client entry may remain. Restarting the process resets the value. If Bluetooth or D-Bus restarts, stop the process and start a new session after the adapter is available.

Logs go to stderr. The application logs registration, errors and aggregate counters without recording message contents or peer addresses. Host logging and phone diagnostic tools are separate. No service unit, boot task or application data directory is installed. Remove the isolated copy and optional venv after testing. Leave shared OS packages and Bluetooth settings alone.

See [architecture and protocol](ARCHITECTURE.md), [test plan](TESTING.md), [security](SECURITY.md), [roadmap](ROADMAP.md), [proposed contributor rules](AGENTS.md) and [licensing scope](LICENSING.md).
