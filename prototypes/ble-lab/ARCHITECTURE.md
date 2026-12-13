# Hardware-independent message experiment

## Boundaries

```text
Phone central (nRF Connect today)
   | BLE discovery, write request, read
BlueZ peripheral on the lab Pi
   | system D-Bus
ble_lab.py                 register, advertise, translate errors, stop
   | read(offset) / write(bytes, offset)
lab_protocol.py            fixed byte table and one volatile reply
```

A single Python asyncio loop uses [BlueZ GATT](https://bluez.readthedocs.io/en/latest/gatt-api/) and [LE advertising](https://bluez.readthedocs.io/en/latest/advertising-api/) via dbus-next. No polling worker, local web server, device driver or persistent cache is needed. BlueZ owns the radio. The library exposes ObjectManager below the GATT root. The advertisement is a sibling object so it stays out of GATT discovery.

The protocol module imports no platform library. Its two operations are a test contract only. There is no general controller API, identity model or downstream action handler.

## Wire contract v1

| Attribute | Definition |
|---|---|
| Primary service | `7ae40001-b6ec-4afb-95ce-a287f25e9e35` |
| Message characteristic | `7ae40002-b6ec-4afb-95ce-a287f25e9e35` |
| Operations | Read and write with response. No notifications, prepared writes or subscriptions. |
| Encoding | Exact ASCII bytes. No delimiter, terminator or framing. |
| State | READY on process start. PING sets PONG. HELLO sets WORLD. Reads leave state unchanged. |
| Failure | Invalid length, unknown value, nonzero write offset or unsupported write mode leaves the reply unchanged. |
| Read offset | Return the suffix, including an empty suffix at the end. Reject larger offsets. |

The largest valid message is five bytes. All frames fit the baseline BLE attribute payload without MTU negotiation. Write acknowledgements and subsequent reads are separate operations. Test one phone at a time. There is no per-peer isolation, and a second writer can replace the value between operations. Error presentation depends on the client's ATT mapping.

## Portability and mobile clients

- **iOS.** A future foreground client can use [Core Bluetooth](https://developer.apple.com/documentation/corebluetooth/cbcentralmanager) as a central. Provide a [Bluetooth usage description](https://developer.apple.com/documentation/bundleresources/information-property-list/nsbluetoothalwaysusagedescription), handle denied access, discover by UUID, wait for the write callback and explicitly read. Background discovery, restoration and locked-screen behavior require separate evaluation.
- **Android.** Use a foreground GATT client and serialize operations through callbacks. For Android 12+ targeting API 31 or later, account for runtime SCAN and CONNECT permissions and review [legacy and location requirements](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions). A central-only client need not advertise. Validate intermittent connections and vendor power management separately.
- **ESP32 and other peripherals.** A future adapter could map the same byte vectors to [ESP-IDF NimBLE](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/bluetooth/nimble/index.html) callbacks. Reimplement the state table in the target language. Keep UUIDs, offsets, rejection behavior and reset semantics stable. D-Bus paths, logging, signal handling and adapter names remain Linux-specific. Test byte order using the canonical UUIDs shown on the phone.

No native app, firmware or background behavior has been implemented or tested.
