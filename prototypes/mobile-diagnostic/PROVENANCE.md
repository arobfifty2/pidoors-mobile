# M4.7 · Review an unsigned lab delivery

Preparation only. The original M4 installation hold remains in force pending resolution of the Firefox warning. This workflow does not retrieve or clear the incident artifact. Never use a new build to adjudicate an old download warning.

## Before authorizing a future run

Review this diff independently of the application. The provenance branch is based on #6. It contains neither #9 nor #10. Only a subsequently reviewed ref containing both the selected app and these controls should be used for combined testing. Record that ref and commit, check current Actions allowances, storage, toolchain and signature update availability. Approval covers a manual Intel macOS job (45-minute limit) and a separate Ubuntu validation job (25-minute limit). No push or PR trigger. Both jobs inherit only contents: read. No Apple credentials, signing actions, permission expansion, OIDC, attestation write, publishing or installation.

The unchanged shell build creates an unsigned device IPA with embedded JS. The original separate one-day IPA artifact is visible before analysis finishes. Its availability is not authorization to download or install. Keep browser protection enabled. Follow the existing Windows sideloading guide only after the review gate below, using the approved application revision instead of the earlier M4 branch.

## Evidence contract

The public Lab-evidence artifact has a 14-day limit, subject to repository retention. It contains only these generated records.

- build.json records the checked-out commit, workflow commit and file digest, run and attempt, runner image, architecture, toolchain, template, npm and original Podfile.lock digests and unsigned IPA SHA-256.
- Podfile.lock retains the resolved PODS graph, spec and Podfile checksums and CocoaPods version. The original must match Pods/Manifest.lock. Declarations and source sections containing paths and URLs are omitted from the retained public copy. This sanitized copy is evidence only. Do not use it as a reproducible installation lock. Exact original lock bytes are transient on the runner.
- npm.json contains every package-lock entry including optional and development components. pods.json records resolved native pods and subspecs. sbom.cdx.json is a CycloneDX 1.6 component inventory covering both sets. It does not assert every listed package ships in the binary.
- frameworks.json records the eight reviewed framework identities and executable hashes plus the app and JS bundle hashes. Changes to that inventory require review. delivery.json binds the run's artifact ID and outer ZIP SHA-256. SHA256SUMS covers the seven records.
- Never retain raw environment dumps, signed download links, absolute build paths, provisioning material, binaries or scanner transcripts in evidence. Treat dependency and framework names as public metadata. Review new dependencies for disclosure risks before dispatch.

The validator retrieves only the current run's artifact ID, preserving the ZIP. It checks its digest against the upload output and uses the separately pinned inspector from 97d5bd9 to verify the inner IPA digest, perform static inventory and scan with updated ClamAV definitions. Only the in-process expected hashes are set for this future delivery. The historical acquisition path is never invoked. Inspector images and behavior stay pinned. Check freshness before any future run. Failed refresh, missing coverage, unknown files or findings keep the result on HOLD. The inspector retains its conservative Expo findings even for recognized identities. The report is in the validation job summary subject to Actions log retention. No third-party sample submissions.

## Mandatory human review

1. Record the revision, reviewer, date, artifact ID, run and attempt. Verify the workflow and source SHA against the approved revision. Check SHA256SUMS and compare both delivery hashes with the independent validation summary and GitHub digest.
2. Compare npm and native deltas, lock hashes, SBOM, toolchain and all framework identities and hashes with prior accepted evidence. Investigate changes and reconcile each scanner finding. Scanner errors and missing evidence remain unresolved. The inspector may intentionally report a finding on an expected component. Document individual dispositions and preserve the original result.
3. Keep the app on hold for any unresolved warning, hash mismatch, detection, unexplained change, incomplete review or expired evidence. Record an explicit decision on the PR before considering any installation. Do not bypass blocked downloads. Approval is scoped to the specific lab artifact. Distribution and integration require licensing clarification and independent security review.

Records are unsigned and from the same workflow trust domain. A separate runner independently checks delivery consistency, not a compromised builder's truthfulness. No private evidence vault is configured. A trusted custodian must retain any permitted private evidence separately. Run local synthetic tests from scripts with python3 -B -m unittest. No action dispatch is needed for them.
