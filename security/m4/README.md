# Original M4 binary review

One disposable Linux job for [run 49183485321](https://github.com/arobfifty2/pidoors-mobile/actions/runs/49183485321), artifact 16705862247 only. This review never builds, signs, installs or launches the app. It never submits samples to third parties.

## Approval and deadline

The ZIP expires **2026-12-15 00:28:12 UTC** (December 14, 7:28:12 pm EST). After review the workflow and helpers must be present on the default branch for [manual dispatch](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow). Before approval, verify the exact revision and current image pins. Only after approval, use Actions → M4 original artifact review → Run workflow → main and check the approval box. Select the security workflow, never the IPA build. No parameters select other inputs. Expired or mismatched evidence fails closed.

Budget one standard ubuntu-24.04 job with a 25-minute timeout. [Public standard compute is free](https://docs.github.com/en/billing/concepts/product-billing/github-actions) under current pricing. No Actions artifact or cache is created. The report is in the public job summary, subject to log retention. Save its text in the incident record.

## Evidence and isolation

The actions:read token is supplied to the acquisition step only as GH_TOKEN. Checkout uses contents:read without persisted credentials. Verify the original GitHub run, attempt, head commit, digest and size before processing. The archive request uses the GitHub API once and follows a checked HTTPS storage location without credentials. Never expose temporary URLs or add debug output. The ZIP and unsigned IPA are independently hashed against constants in review.py.

The runner provides Docker and Python for orchestration. Its OS patch level can change. Pin checkout by commit and the official ClamAV 1.5.5 and Python 3.13 slim Bookworm Linux amd64 images by digest. FreshClam updates definitions without mounting evidence. Only offline, unprivileged containers see the sample during inspection. They run with a read-only root, dropped capabilities, no Docker socket and no GitHub credentials. The inspector writes flat files to a staging directory. The scanner mounts evidence read-only. Host orchestration checks each nonempty input for explicit scanner coverage.

The summary extracts hashes, ARM64 Mach-O types and dependency references, Bluetooth usage keys, selected plist settings, resource counts, literal host counts, scanner status and finding counts. Unknown identifiers and potential secret values are withheld. Unsupported executables, signature commands requiring entitlement review, suspect content, incomplete results and scanner errors require human review. This is a targeted check. It does not decode signed entitlements, fully parse Hermes bytecode, determine runtime behavior, establish absence of secrets or certify an IPA for installation. False alerts are possible. Do not publicly submit samples based solely on this report.

## Retention

No designated private evidence vault or approved encryption recipient is configured. This run deliberately discards its working copies and cannot preserve the original after GitHub expiry. Do not upload evidence to this public repository, logs, Actions artifacts or cache. An authorized evidence custodian must separately preserve the original intact ZIP in an approved private quarantine before expiry. Record source IDs, time, byte count, SHA-256, custodian and access history. Changing default retention does not retroactively extend this artifact. If the original expires, stop. A new build cannot establish the original bytes.

## Offline tests

From security/m4 run `python3 -B -m unittest -v`. Synthetic archives, data-only header fixtures, HTTP mocks and Docker mocks exercise controls without downloading or running the original. Container compatibility, registry availability, FreshClam, live scan coverage and GitHub execution remain untested until the approved run.
