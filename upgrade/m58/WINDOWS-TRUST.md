# Windows browser trust · Firefox HTTPS confirmed by operator

The operator now reports that Firefox trusts the dedicated PiDoors Web CA and HTTPS works. Firefox Developer Tools confirmed HTTP 401 without authentication and HTTP 403 for the authenticated non-admin. No account deactivation is inferred. This closes the reported Firefox access issue for that profile only. It does not establish which trust store changed, system-wide trust, another browser's trust or explicit iPhone consent.

## Earlier observation

The operator previously reported **Not Secure** on Windows. The server-side checks used an explicit dedicated Web CA, verified the endpoint identity and succeeded. That does not grant trust to another client. The iPhone profile, browser trust and controller MariaDB trust are separate.

## Read-only findings

A local copy of the public PiDoors Web CA certificate was present on the review workstation. It had no private key. Its SHA-256 fingerprint had no matching certificate in either Windows CurrentUser or LocalMachine Trusted Root Certification Authorities store at inspection. The candidate fingerprint is retained in the private operator handoff. This is consistent with missing trust if the browser uses these stores and this is the correct root. Neither assumption has been established. No browser exception, certificate import, live request or server change was made.

## Reference procedure if the warning recurs

1. Record browser, version, profile, actual scheme and host, warning details and exact code. Distinguish plain HTTP, an untrusted issuer, name mismatch, validity errors, an unexpected intermediary and mixed page content. Stop at warnings. Do not enter credentials or continue through an exception.
2. Compare the browser's public leaf issuer, SAN for the exact IP or DNS name, server purpose, validity, system time and chain with the approved Nginx record. If the issuer differs, stop and investigate. Confirm the public CA SHA-256 over an independent channel with the custodian. A downloaded file name is insufficient.
3. Inspect effective browser policy and trust sources. [Windows certificate stores](https://learn.microsoft.com/en-us/windows-hardware/drivers/install/local-machine-and-current-user-certificate-stores) have distinct scopes. [Firefox enterprise guidance](https://support.mozilla.org/en-US/kb/setting-certificate-authorities-firefox) explains OS trust and managed authorities. Record whether this profile has an independent trust store.
4. Obtain separate owner approval before changing trust. Prefer the narrowest supported scope, record who approved it, the certificate fingerprint, removal plan and expiry. Never import the leaf as a root, the database CA or any signing key. An added CA can affect unrelated sites. Address name, chain, time or content faults at their source.
5. Verify the intended HTTPS URL in a fresh browser session without a warning or exception. Record the chain, date and outcome separately from server TLS and iPhone acceptance. If unresolved, record the exact blocker and keep browser acceptance open.
