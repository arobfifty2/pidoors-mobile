# Controller TLS and the 0.4.11 transition

For a legacy CA missing Key Usage, follow the [strict X.509 migration](strict-x509.md) before attempting enrollment. A controller code update alone cannot repair a CA.

## Fresh controller-only installation

Use a reviewed checkout of this fork. The controller needs the **public CA certificate** before the installer runs. The enrollment token is a separate secret and cannot establish trust in the server.

1. On the trusted management server identify the CA that signed both the MariaDB and HTTPS server certificates. The native installer stores its public certificate at `/etc/mysql/ssl/ca.pem`. Record its fingerprint from a trusted console.

   ```sh
   openssl x509 -in /etc/mysql/ssl/ca.pem -noout -subject -dates -fingerprint -sha256
   ```

2. Transfer only `ca.pem` through an authenticated channel, such as SSH with an independently verified host key or trusted removable media. Never transfer `ca-key.pem`, server keys or the whole certificate directory. Do not use HTTP or bypass HTTPS verification to obtain the CA.
3. On the controller compare the SHA-256 fingerprint below with the value confirmed independently on the server. Stop if it differs, the certificate is expired, or the source is uncertain. On a **fresh** controller, place that verified file as follows.

   ```sh
   openssl x509 -in ./ca.pem -noout -subject -dates -fingerprint -sha256
   sudo install -d -m 0755 /opt/pidoors/conf
   sudo install -m 0600 ./ca.pem /opt/pidoors/conf/ca.pem
   ```

4. Run `sudo bash install.sh` from the reviewed checkout. Select controller only. Use the server IP present in the subject alternative names of both server certificates. An IP address requires an IP SAN. The installer sets the controller's file ownership. Full server/controller installations copy the local server CA automatically.

With an enrollment token, signing uses authenticated HTTPS. A failed signing request stops installation. Leaving the token blank explicitly selects polling with a local self-signed listener. This never relaxes database TLS. Correct any CA, clock or SAN issue before retrying. If configuration has already been written, preserve it and investigate the reported error instead of rerunning the fresh installer.

## Existing 0.4.11 controller

Automatic controller updates are disabled. The old updater follows upstream and must **not** be used to obtain this patch. Neither upstream nor fork releases are selected. The separate management server updater still targets upstream. Do not use it to maintain this fork.

- Work on an offline, stopped installation with no pending updater process. First make a protected backup of the whole installation and service configuration. Verify the CA as above, especially if the old installer downloaded it. Review any existing updater-specific sudoers grants with the system administrator. The offline tool does not change system policy.
- Confirm the installed version is 0.4.11, the controller virtual environment has PyMySQL 1.1.1 and the patched source is a trusted, matching checkout. The tool does not install dependencies. Run from the checkout using a trusted Python interpreter. For an offline copy mounted at `/mnt/controller/opt/pidoors`:

  ```sh
  sudo python3 -I tools/upgrade_controller_0411.py --target /mnt/controller/opt/pidoors
  ```

- The tool checks the version, configuration and CA readability, then stages the disabled updater, TLS helper and daemon before replacing them individually in that order. It leaves VERSION, configuration, keys, cache, virtual environment and database untouched. No services start. A successful copy does not prove server connectivity.
- On any error, keep the installation stopped. Preflight failures leave existing files unchanged, which may include the upstream updater. If a replacement fails, the previous daemon remains until the last rename. The disabled updater and matching helper can remain installed. Correct the cause and retry. For recovery use the protected backup in isolation and keep upstream updates disabled. The three renames are not a single transaction.
- Validate with disposable MariaDB and synthetic identities before any rollout. Include valid and mismatched IP identities, unrelated CA, absent TLS and interrupted upgrades.

## Docker simulation

Compose publishes only the server's public CA into a dedicated volume mounted read-only by the simulated controller. The database certificate includes DNS name `server`. Existing simulation volumes with incompatible certificates stop for offline review. No automatic certificate replacement occurs. The optional alphanumeric `ENROLLMENT_TOKEN` must match on both containers. Use disposable credentials only. Rebuild both images together. Do not mount host devices, production volumes or production credentials.
