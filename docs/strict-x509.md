# PiDoors 0.4.11 lab migration for strict X.509 verification

This is a certificate-only maintenance procedure for Debian 13 and Raspberry Pi OS 13. Rehearse it on an isolated copy with simulated doors first. Do not rerun the installer, run the controller updater, initialize MariaDB or regenerate passwords. The earlier controller TLS patch remains necessary. If it is already installed, there is no need to repeat the code transition.

## Decide whether to preserve the key

Strict verification error 92 at depth 1 identifies a CA without Key Usage. The certificate is signed, so the remedy is to issue a new CA certificate. Editing the PEM or redistributing the old file cannot fix it.

The staging tool accepts the stock self-signed PiDoors CA with critical CA basic constraints, a standard subject key identifier (SKI), optional authority key identifier (AKI), no Key Usage and a matching RSA key of at least 2048 bits. It keeps the subject, public key, SKI and original validity window. The candidate has a new serial and SHA-256 fingerprint, critical CA constraints with path length zero, and critical certificate-signing and CRL-signing usage. It permits only direct leaf issuance.

Keep the existing key only if its provenance and custody are trusted. The signing API has access to that key. If the key is missing, exposed, suspect, expired in the context of this CA, or subject to another policy, stop and plan a separate trust rotation. Do not use this procedure for intermediate CAs, custom constraints or multiple roots.

An unchanged leaf may still fail because of an AKI tied to the previous issuer serial, missing AKI, wrong SAN, unsuitable usage, an expired certificate or a different signer. Preserve only leaves that pass all strict checks. A self-signed polling listener is not a CA-issued leaf. Never import it as a root. Inventory any clients that pin the old certificate fingerprint.

## 1. Freeze and back up

Use a maintenance window. Keep controllers stopped and isolated throughout preparation. Suspend signing and updates. Check clocks, the configured database address, actual MariaDB and Nginx certificate paths and each controller's listener mode. Use the IP in the controller's existing sqladdr, not a convenient alias. Confirm which names or IPs the management server uses for push.

On the management server, work in a root shell with a protected, encrypted backup location. The examples use stock native paths. Stop if paths are symlinks or differ from your inventory. Record ownership and modes. Keep keys local to their original machine.

```sh
set -eu
umask 077
B=$(mktemp -d /root/pidoors-ca-backup.XXXXXXXX)
printf 'Record this server backup path: %s\n' "$B"
cp -a /etc/mysql/ssl "$B/mysql-ssl"
cp -a /etc/ssl/certs/pidoors.crt /etc/ssl/private/pidoors.key "$B/"
cp -a /var/www/pidoors/ca.pem "$B/web-ca.pem"
openssl x509 -in "$B/mysql-ssl/ca.pem" -noout -subject -dates -fingerprint -sha256
openssl x509 -in "$B/web-ca.pem" -noout -fingerprint -sha256
```

On **each controller**, independently back up its configuration directory including listener files and the public CA. The backup contains credentials. Never upload it to GitHub or copy it to the management server.

```sh
set -eu
umask 077
C=$(mktemp -d /root/pidoors-controller-backup.XXXXXXXX)
printf 'Record this controller backup path: %s\n' "$C"
cp -a /opt/pidoors/conf "$C/conf"
openssl x509 -in "$C/conf/ca.pem" -noout -dates -fingerprint -sha256
```

Compare every old CA fingerprint over an independent trusted channel. Resolve any difference before proceeding. Transfer only public CA-signed listener certificates to the protected server staging directory using authenticated transport. Record each listener's expected IP or DNS name. No SQL, service configuration or credential changes are part of this migration.

## 2. Stage and validate on the management server

Use the reviewed fork checkout with Python 3.13, the Debian python3-cryptography package (cryptography 42 or newer) and OpenSSL 3.x. Verify the retained keys correspond to their current certificates. Run the following inside the same protected server shell. Substitute your own addresses and public listener filenames. Repeat the listener argument for every CA-signed controller. Omit it only when there are none.

```sh
check_pair() {
    openssl x509 -in "$1" -pubkey -noout > "$B/cert.pub"
    openssl pkey -in "$2" -pubout > "$B/key.pub"
    cmp "$B/cert.pub" "$B/key.pub"
}
check_pair "$B/mysql-ssl/ca.pem" "$B/mysql-ssl/ca-key.pem"
check_pair "$B/mysql-ssl/server-cert.pem" "$B/mysql-ssl/server-key.pem"
check_pair "$B/pidoors.crt" "$B/pidoors.key"

SERVER_IP=192.0.2.10
python3 -I tools/stage_strict_ca.py \
  --ca "$B/mysql-ssl/ca.pem" --key "$B/mysql-ssl/ca-key.pem" \
  --db "$B/mysql-ssl/server-cert.pem" "$SERVER_IP" \
  --web "$B/pidoors.crt" "$SERVER_IP" \
  --listener "$B/sim-listener.crt" 192.0.2.11 \
  --output "$B/candidate.pem"
openssl x509 -in "$B/candidate.pem" -noout -dates -fingerprint -sha256 -text
```

The tool checks the CA signature, lifetime, key, profile, exact leaf SANs, chain, server purpose and identity. It calls OpenSSL with strict verification and only the candidate as trusted CA. It never starts services, contacts hosts, writes private keys or overwrites an existing output. Trust the output only after a zero exit status. Record the new fingerprint. Validate additional service names using the matching verification flag, for example:

```sh
openssl verify -x509_strict -check_ss_sig -purpose sslserver \
  -verify_hostname pidoors.local -trusted "$B/candidate.pem" "$B/pidoors.crt"
```

If any check fails, **do not cut over**. Identify the affected leaf and arrange reissuance from its verified key or CSR with the server_leaf profile and correct SANs in an isolated maintenance copy. The tool intentionally does not issue replacement leaves or bypass failed checks. For a nonstandard chain use a separately reviewed PKI migration.

## 3. Replace only public CA copies

Keep services quiescent. Transfer only candidate.pem to each controller over an authenticated channel. Verify the candidate fingerprint independently on every machine. Never distribute ca-key.pem. Keep the old and new CA out of the same bundle because they have the same subject and key.

Define the following function in each root shell. It requires an existing regular destination, preserves owner and mode, validates the staged file, and renames it on the same filesystem. These are individual atomic replacements, not a distributed transaction.

```sh
replace_ca() {
    test -f "$2" && test ! -L "$2" || return 1
    temp=$(mktemp "$2.stage.XXXXXXXX") || return 1
    cp --preserve=mode,ownership "$2" "$temp" || return 1
    cat "$1" > "$temp" || return 1
    cmp "$1" "$temp" || return 1
    openssl x509 -in "$temp" -noout -fingerprint -sha256 || return 1
    mv -fT "$temp" "$2"
}
```

On the server, with MariaDB and web services stopped for the cutover:

```sh
replace_ca "$B/candidate.pem" /etc/mysql/ssl/ca.pem
replace_ca "$B/candidate.pem" /var/www/pidoors/ca.pem
```

On each stopped lab controller, assuming the verified public candidate is at /root/candidate.pem:

```sh
openssl x509 -in /root/candidate.pem -noout -fingerprint -sha256
# Compare with the recorded server fingerprint before continuing.
replace_ca /root/candidate.pem /opt/pidoors/conf/ca.pem
```

Update separately managed trust copies or explicit pins from the verified fingerprint. Review the server signing endpoint and its matching includes/tls.cnf together before resuming enrollment. Keep the database certificate, all keys, configuration, caches and credentials unchanged. Recheck installed fingerprints and repeat strict verification against the installed CA. Check Nginx configuration. Bring up the isolated management services first and confirm both database and HTTPS identities, then test only a simulator with synthetic credentials. Check that an unrelated CA and wrong IP still fail. Do not connect production hardware for validation.

## 4. Roll back on any failed check

Keep controllers stopped. Quiesce the management services again. Use the recorded B and C backup paths and the same replace_ca function. On the server:

```sh
replace_ca "$B/mysql-ssl/ca.pem" /etc/mysql/ssl/ca.pem
replace_ca "$B/web-ca.pem" /var/www/pidoors/ca.pem
```

On every affected controller:

```sh
replace_ca "$C/conf/ca.pem" /opt/pidoors/conf/ca.pem
```

Restore corresponding external pins and trust copies. Verify the original fingerprints and file permissions, and confirm the original leaves, keys and configuration are unchanged. This returns to the original certificate state **including error 92**. Keep affected clients offline until corrected. Never disable strict mode, switch to plaintext or downgrade Python. No database restore is required for this CA-only change.

## Docker and regression testing

For an existing simulation, stop both containers and back up the entire named database volume before changing it. Use an offline copy of its ssl directory. The CA, signing key and database certificate filenames match the native names. Nginx uses nginx.crt and nginx.key in that directory. Use server as the database and HTTPS identity and separately verify localhost for the health check. If validation succeeds replace only ssl/ca.pem in the offline volume. Rebuild both images together. The server publishes the public CA to the dedicated trust volume. Restore the original CA and trust copies on failure. Do not delete or reinitialize db_data.

Run the repository tests with PyMySQL 1.1.1 and the above Python dependencies:

```sh
python3.13 -m unittest discover -s tests -p 'test_*.py'
```

The tests use temporary certificates and memory BIOs. No database, GPIO, Docker service or network peer is required.
