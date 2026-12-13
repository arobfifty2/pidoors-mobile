# PiDoors 0.4.11 controller TLS lab results

The lab operator reported a successful upgrade and CA migration for [PR #1](https://github.com/arobfifty2/pidoors-mobile/pull/1). The existing controller connected to MariaDB with certificate verification enabled, registered automatically and synchronized its cache. The management dashboard showed `labdoor01` online.

## Lab environment

| Component | Reported configuration |
| --- | --- |
| Management server | Debian 13 Trixie with MariaDB and Nginx |
| Controller | Raspberry Pi Zero 2 W running Raspberry Pi OS 13, 32-bit ARM |
| Controller software | Python 3.13.5, PyMySQL 1.1.1, OpenSSL 3.5.10 |

## Verified in this lab

| Check | Observed result |
| --- | --- |
| Original regression suite | All 12 tests passed on the Raspberry Pi. |
| [Offline controller upgrade](controller-tls.md) | The existing 0.4.11 installation upgraded successfully. |
| [Strict X.509 CA migration](strict-x509.md) | The migration preserved existing private keys and all three service certificates for MariaDB, Nginx and the controller listener. The CA certificate itself was reissued. |
| Management services | MariaDB and Nginx were operational after migration. |
| Independent OpenSSL verification | Strict verification passed. OpenSSL negotiated TLS 1.3 with AES-256-GCM and the X25519MLKEM768 group. |
| Controller operation | The controller established a verified MariaDB connection, registered automatically and synchronized its cache. The dashboard confirmed online status. |

The negotiation details come from the independent OpenSSL check. The lab report did not identify the cipher or group negotiated by the controller's PyMySQL session.

## Separate automated evidence

The earlier isolated Python 3.13.5 run passed 18 tests using synthetic certificates and in-memory TLS. It reproduced error 92, verified same-key CA repair and exercised rejection of invalid identities and incompatible chains. The Raspberry Pi result covers the original 12 tests. The six additional tests were not reported as run on ARM.

## Outside this lab result

- Fresh native installation, new certificate issuance and end-to-end signed listener enrollment. Automatic database registration does not establish that listener enrollment or push commands work.
- Docker Compose startup and migration of persistent Docker volumes.
- Rollback, interrupted migration and verification failure handling on the Pi.
- Physical readers, door actuation, Bluetooth credentials and production operation.

This result supports retaining the certificates in this lab. Other installations must validate each certificate and identity against their own candidate CA before replacement.
