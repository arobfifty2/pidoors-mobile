# M5.8 targeted update only

Requires separate approval, Debian 13, root Bash, PHP 8.4 FPM, Python 3.13 and the existing standard installation at 4adbd281082903d3dc723aeae61c7f1c43b39f9e. Confirm a recoverable server backup, working original portal and a quiet maintenance window with sessions drained. No concurrent changes. Preserve the approved archive and original recovery files. Use the independently reviewed SHA-256 and full commit, not values read from the package. Transfer the archive to the operator home directory on pidoors-srv01 and start there.

```bash
sudo -s
set -euo pipefail
umask 077
read -rp 'Approved full source commit: ' REV
read -rp 'Approved archive SHA-256: ' HASH
[[ $REV =~ ^[0-9a-f]{40}$ && $HASH =~ ^[0-9a-f]{64}$ ]]
A=pidoors-m58-targeted-${REV:0:12}.tar.gz
D=$(mktemp -d /root/m58-targeted.XXXXXXXX)
echo "Record recovery path $D/m58-targeted"
install -m 600 "$A" "$D/$A"
cd "$D"
printf '%s  %s\n' "$HASH" "$A" | sha256sum -c -
tar -xzf "$A" --no-same-owner
cd m58-targeted
sha256sum -c SHA256SUMS
test "$(cat SOURCE_REVISION)" = "$REV"
read -rp 'Absolute dedicated public Web CA PEM path: ' WEB_CA
openssl x509 -in "$WEB_CA" -noout -fingerprint -sha256
```

Stop and compare the fingerprint with the custodian's independent record. Do not use the MariaDB CA. Run preflight and review inventory before applying.

```bash
cat inventory.json
python3 -B target.py check --web-ca "$WEB_CA"
python3 -B target.py apply --web-ca "$WEB_CA"
python3 -B target.py verify --web-ca "$WEB_CA"
```

Inventory maps mobile/ to /var/www/pidoors/includes/mobile/ and ui/ to /var/www/pidoors-ui/. Only history.php, two versioned JS assets, routes.php and index.html are published in that order with an FPM reload before switching the portal. Old assets stay available. The updater checks the served index, anonymous 401 and synthetic bearer 403 on the events URL over strict IP-verified HTTPS. These denials occur before dispatch and cannot prove successful authenticated history.

## Acceptance

Use normal sessions only with fictional lab accounts. Hard refresh Cards. Confirm the original physical list and search without mutations. In mobile history select two known fictional employees with distinct records and one with over ten events. In browser Network confirm GET /api/v1/admin/employees/{id}/events returns 200 and the selected employeeId, newest first. Check UTC, revisions, reason, correlation, recorded actor or unknown, and state transitions against the fixture. Confirm /events/before/{cursor} continues without overlap. Switch employees and confirm no stale rows. A separate signed-in fictional viewer opening the same URL must receive 403. Do not export cookies or session traces. Check unchanged employee status. Record results before reopening sessions.

## Recovery

On failure stop traffic and use the same verified extraction in a fresh root shell. The updater saves original bytes and ownership under /root/pidoors-m58-history before publication. A normal publication failure attempts automatic restoration. After interruption or failed acceptance run the following even if restoration already started.

```bash
sudo -s
set -euo pipefail
read -rp 'Recorded absolute extraction path ending in /m58-targeted: ' DIR
cd "$DIR"
sha256sum -c SHA256SUMS
python3 -B target.py rollback
read -rp 'Absolute Web CA PEM path: ' WEB_CA
python3 -B target.py check --web-ca "$WEB_CA"
```

Rollback restores the original index and router, reloads FPM and removes only matching files recorded as absent. Identical pre-existing files survive. Reload browsers and confirm original Cards, login and anonymous denial. Retry from check using the same release. If no original.json was published no destination write began. Run check before retrying. On drift, corrupt backup or reload failure keep maintenance active, reconcile against the verified backup and retry rollback. Never delete the recovery directory to bypass checks. No SQL restore or full uninstall. CARDS-001 remains separate (legacy unscanned insert on strict NOT NULL card_id).

## Release rehearsal

From a verified clean revision build the standard portal with locked dependencies. Run python3 upgrade/m58/build_target.py ORIGINAL_ARCHIVE FULL_REVISION OUTPUT_DIRECTORY then extract in an empty private directory and run python3 upgrade/m58/test_target.py EXTRACTED_M58_TARGETED ORIGINAL_ARCHIVE. The offline test mocks HTTPS and FPM. Debian process, permissions and actual HTTPS checks remain operator gates.
