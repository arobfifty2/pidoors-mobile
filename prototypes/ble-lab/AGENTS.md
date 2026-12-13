# Proposed contributor guidance for this directory only

- Keep this experiment independently authored and runnable with only the documented dependencies. Do not copy upstream PiDoors code or assets. See [licensing scope](LICENSING.md).
- Keep the byte contract in lab_protocol.py and BlueZ details in ble_lab.py. Preserve the fixed synthetic vocabulary. Review any wire change together with tests and phone instructions.
- Do not connect to credentials, identity providers, databases, door services, GPIO, Wiegand, relays or real access decisions.
- Run offline tests from this directory. No CI or automated test may require Bluetooth hardware, a system bus, a phone or a production network.
- Record test environment and evidence. Clearly label simulated, observed and pending results. Never commit secrets, packet captures, phone identifiers or private logs.
- Require separate approval for hardware exercises, deployment, distribution or expanding the security boundary. Keep changes in this directory. Do not modify the TLS branch.
