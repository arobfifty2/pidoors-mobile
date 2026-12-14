# M5.8.1–4 · In-place candidate for pidoors-srv01

Review before use. Commands below change the existing development installation only when explicitly run. No VM, new database service, Node gateway or PHP development server. Keep administrators out during the maintenance window. Keep the normal updater from replacing this branch. Keep controllers running as-is. Synthetic only. Independent security and licensing review remain integration and distribution gates.

**Already running 0058.1?** Follow [the closeout procedure](CLOSEOUT.md) for a portal-only update. Do not use the original installation or rollback commands below on an active M5.8 deployment. The original artifact and original source revision remain unchanged.

## Contents

One versioned migration for access adds the nine reviewed m52 tables plus m58_profiles, with a separate m58_migrations ledger. No seed data, card backfill, changes to users, door permissions or original columns. The admin role is rechecked in users.users. The portal uses the installed session, CSRF protection, same-origin writes, idempotency keys and If-Match. The admin API remains under /api/v1/admin/. The employee API supports GET /api/v1/me/state and POST /api/v1/me/enrollments/{id}/accept. Both run in the existing api.php via PHP-FPM. Direct access to the includes tree must stay blocked. The installer inserts only the small hook from the reviewed api.php into the installed router, preserving local code and config. Review local customizations before proceeding.

Only the server creates one-use random 24-byte invitation codes. Only the first admin response contains the code. Its digest expires after 15 minutes. Acceptance consumes it under lock and returns a separate random one-hour, read-only session for that device. Only digests persist. No credential, audit event or retry receipt contains the secret. The phone keeps the profile in memory. This is a synthetic bearer demonstration without real identity proof, secure hardware binding or refresh tokens. Restart, logout or timeout requires fresh enrollment. If acceptance succeeds but its reply is lost, check the device and retire it before starting over. A lost invitation response requires cancel and reinvite. Share codes privately, never in logs, chat, URLs or screenshots. Admin UI clears a displayed code on page hide or after two minutes. No email delivery.

## Review and transfer

On Windows use the supplied tar.gz and compare its exact SHA-256 against the reviewed release. Use your normal SSH user with sudo. Example from the folder containing the archive:

    Get-FileHash .\pidoors-m58.tar.gz -Algorithm SHA256
    scp .\pidoors-m58.tar.gz "$($env:USERNAME)@192.168.0.195:pidoors-m58.tar.gz"

Replace the account if different. On Debian start from the receiving account's home directory. Verify the SSH host and keep the extracted release and backups private. Do not reuse a previous extraction directory.

    cd "$HOME"
    sudo install -m 600 pidoors-m58.tar.gz /root/pidoors-m58.tar.gz
    sudo -i
    cd /root
    sha256sum pidoors-m58.tar.gz

Stop if the hash differs. Then:

    test ! -e /root/pidoors-m58 && tar --no-same-owner -xzf pidoors-m58.tar.gz
    cd /root/pidoors-m58
    sha256sum -c SHA256SUMS
    cat SOURCE_REVISION
    cat hook.txt
    cat 0058.1.sql
    read -r -p 'Approved absolute public Web CA PEM path: ' WEB_CA
    openssl x509 -in "$WEB_CA" -noout -fingerprint -sha256
    # Compare the fingerprint out of band before proceeding.
    python3 -B install.py check --web-ca "$WEB_CA"

Requires Debian 13, installed 0.4.11 VERSION, /var/www/pidoors and /var/www/pidoors-ui, PHP 8.4 FPM and PDO MySQL, MariaDB socket admin and current Nginx. No dependency installs on the server. Requires InnoDB, signed INT primary keys on cards/access_groups/access_schedules and local access to the users and access schemas. The existing application connection must read users.users and have SELECT/INSERT/UPDATE on access.*. No grants are changed. Check sufficient storage for an uncompressed SQL dump, web backup and compressed archive. Do not use the upstream installer or database_migration.sql.

## HTTPS and recovery checkpoint

The bundled employee origin is https://192.168.0.195 on 443. Existing site must serve the portal and forward /api/* to /var/www/pidoors/api.php. The checker requires a trusted chain, strict X.509 verification, current validity, matching IP SAN and no redirects. Supply exactly one authenticated public Web CA PEM via --web-ca. No automatic trust-store or database CA fallback. Use the same reviewed file for all steps. Backup includes its resolved public path. Back up any custom web leaf/key paths separately. The offline signing key must never be present. Stop on a mismatch and review web certificate configuration separately. Do not change MariaDB or controller trust. Check Nginx includes fastcgi_params with HTTPS on for TLS. If headers are stripped, review forwarding HTTP_AUTHORIZATION to PHP in the existing API location. Avoid duplicate directives. No Nginx change or restart is part of this package.

    openssl s_client -connect 192.168.0.195:443 -verify_ip 192.168.0.195 -CAfile "$WEB_CA" -verify_return_error -x509_strict </dev/null
    openssl x509 -in "$WEB_CA" -noout -fingerprint -sha256
    df -h /root /var/www
    python3 -B install.py backup --web-ca "$WEB_CA"

First verify a current backup of this VM in existing Proxmox storage. The command above additionally dumps access and users, archives the two web roots and Nginx/PHP/MySQL configuration including the standard web certificate and key, and retains the old router and UI entry for selective rollback. Protect these sensitive files. Back up any custom paths separately. Validate a protected off-host copy. Integrity checks alone do not establish restore readiness.

## Apply only after approval and successful check

Use the exact Backup path printed above. Keep the same root shell. Do not type an example timestamp.

    read -r -p 'Exact backup directory: ' B
    (cd "$B" && sha256sum -c SHA256SUMS)
    python3 -B install.py apply "$B" --web-ca "$WEB_CA"
    python3 -B install.py verify --web-ca "$WEB_CA"

Stop on any error. DDL commits independently. The ledger records source and normalized SHOW CREATE TABLE hashes. An interrupted journaled step resumes before or after CREATE TABLE. In the latter case the installer requires zero rows and compares the shape against a newly created empty reference table with a random name, removing only its own reference afterward. Untracked existing tables or shape drift cause a stop. Resolve partial unrecorded DDL by comparing SHOW CREATE TABLE with the reviewed file before any manual recovery. Never blindly drop tables. Tracked steps can resume. After migration the installer stages PHP modules and hashed assets, patches the API, reloads PHP-FPM and checks mixed-authority rejection and both anonymous denials before switching index.html. Errors during publication attempt automatic web rollback. No controller, updater, Nginx, SQL grants or service installation changes. A server reload may briefly interrupt portal calls.

## Functional acceptance and recovery

1. Hard-refresh, sign in as an administrator and inspect dashboard, existing Physical Cards, groups, schedules, audit and read-only controller health. Compare existing card records before and after. CARDS-001 remains open. No physical scans or door commands.
2. Cards → Enrollment → Add employee → Indigo. Select Fictional Indigo → Invite employee. Confirm code appears once. Test Cancel and invite again. Check a non-admin cannot use the new API. Keep bearer values out of logs.
3. After a separately approved and independently validated employee IPA, verify HTTPS on the phone with normal OS trust. Verify any dedicated public CA fingerprint independently before manual trust. Never export any private key. Trusting a private root is device-wide. Follow https://support.apple.com/en-ie/102390 and remove temporary trust after testing.
4. On Home enter the code, view and accept. In Cards → Mobile credentials issue, suspend, reinstate, revoke and replace. Refresh after each and confirm Activity, current/stale behavior, independent BLE diagnostics, no admin controls and no physical enforcement. Deactivate employee and verify session denial. Reactivation cannot restore retired records.
5. Retain the original M4 simulation installation. Native workflow remains manual. No native build authorized. Employee bundle ID com.arobfifty2.pidoors.employeelab. Review source and workflow revision, pinned runner and toolchain, locked dependency inventory, Podfile.lock, SBOM, all eight native framework hashes, independent ZIP/IPA checks, secret and permission inspection, complete antivirus coverage, every HOLD and signing identifier before installation. Never bypass download protections.

To roll back the application, use the same archive and exact backup path:

    cd /root/pidoors-m58
    read -r -p 'Exact backup directory: ' B
    python3 -B install.py rollback "$B"
    nginx -t
    systemctl is-active nginx mariadb php8.4-fpm

Rollback disables mobile routes, restores the previous router and index and archives the inactive server modules under includes. Hashed assets remain to support cached clients. Additive data and audit stay intact. Wait for all one-hour sessions and pending invitations to expire before re-enabling after rollback. A new attempt needs a fresh backup. For a database disaster take a fresh capture, stop writes and reconcile newer events before restoring either SQL or Proxmox backups. Full database imports are intentionally never automated.

## Reproduce on a development workstation from this PR

Use Node 22.24.0, npm 10.9.9, Python 3.13 and PHP 8.4 with PDO SQLite for tests only. From repository root:

    php upgrade/m58/test.php
    python -B upgrade/m58/test_upgrade.py
    python -B upgrade/m58/test_web_ca.py
    cd pidoors-ui
    npm ci --ignore-scripts --no-audit --no-fund
    npm run build
    cd ..
    python -B upgrade/m58/maria.py <MariaDB-bin-directory> <PHP-executable>
    python -B upgrade/m58/package.py pidoors-m58.tar.gz <reviewed-40-character-commit-SHA>

The independent MariaDB regression uses the existing review/m53 test process on the workstation, the versioned DDL, separate migration grants and 0.4.11 application grants. Never run fixture scripts on the server. It tests active and suspended time-based expiry, replacement at the observed revision, rollback and replays. Preflight compares seven installed PHP helpers with the packaged fingerprints, validates the effective Nginx configuration via nginx -T and tests the configured application connections and effective schema grants as www-data. A mismatch needs review. Do not grant DDL privileges to the web user. Verify real admin login, CSRF and routing in the installed portal after approved publication.

The package generator includes source revision and authentication fingerprints plus the compiled portal, reviewed hook, mobile PHP files and rules, migration, guide, installer and checksums. Verify the newly printed archive digest if rebuilding. Local SQLite exercises service transactions and route boundaries with stubbed auth callbacks. It cannot verify MariaDB locking, deployed FPM/portal sessions, the server certificate or iPhone behavior.
