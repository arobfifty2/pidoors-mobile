# Test plan and evidence

## Repeatable offline checks

Install the Python dependency in [README.md](README.md) and run from this directory:

```sh
python3 -m unittest discover -s tests -v
python3 ble_lab.py --help
```

The tests construct messages in memory. No system D-Bus connection or physical adapter is opened. Tests cover the fixed vocabulary, offsets, state reset, malformed writes, D-Bus errors, characteristic signatures, ObjectManager serialization, registration order, partial startup, deadline, release and cleanup failures. The discovery test exercises internal serialization APIs in dbus-next 0.2.3. Recheck that test when updating the dependency.

## Manual checks on an isolated target

Follow the [iPhone procedure](README.md#iphone-test-with-nrf-connect). Use one scanner at a time.

| Check | Pass condition |
|---|---|
| Discovery | The primary service and characteristic UUIDs match. A new session reads READY. |
| Exchange | Write PING and HELLO with response. Explicit reads return PONG and WORLD in order. |
| Rejection | NOPE and a three-byte input fail. Reading again returns WORLD. |
| Reconnection | Disconnect, reconnect during the same session and read the last accepted reply. |
| Shutdown | Stop with Ctrl+C. Confirm the process exits, logs counts and stops advertising. Ignore stale scanner rows. |
| Restart and timeout | Restart with --seconds 30. Read READY. Confirm automatic shutdown and ability to register again. |
| Resources | Record idle and active CPU and resident memory, adapter availability and unexpected service interference. No performance threshold has been established. |

For Android, repeat the same byte sequence after granting the required permissions. Record OS versions, BlueZ version, Python version, adapter model, client version, expected/observed replies, duration and cleanup result. Exclude device addresses and personal data.

## Evidence boundary

The operator previously observed working BlueZ advertising and an iPhone connection with nRF Connect. That baseline did not test this implementation. The draft's automated checks use Python 3.13.5 on Windows and the pure Python dbus-next 0.2.3 package. ARM32 execution, real BlueZ registration, radio behavior, phone interoperability, power use and resource measurements remain pending.
