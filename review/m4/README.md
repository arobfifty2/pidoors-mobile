# Combined mobile candidate · M4.3, M4.4 and M4.7

Review only. The original M4 installation remains on hold pending Firefox resolution. No new build, signing, scan of the original artifact or deployment is authorized here.

![Web-rendered fictional identities and Simulation Lab](preview.png)

Based on #6 at ed2ad4d35a15b39e5712885a98a5cbe77b5cac35. Application content comes from #9 at 39c2b22a7b1716fda88fc98c9b8f6a10aff98741 and #10 at 42d773495d1527168fc101915bce64e196d66300. Workflow and evidence code come from #11 at 183f29440921a11c5e38cc378c46f32098d7d51f. No changes to legacy administration, controllers, diagnostics, native packages or the packaging shell script. Face ID and dynamic access decisions remain deferred.

- [Offline enrollment and lifecycle checks](../../prototypes/mobile-diagnostic/SIMULATION.md)
- [Provenance and security limitations](../../prototypes/mobile-diagnostic/PROVENANCE.md)
- [Native build procedure after explicit approval](../../prototypes/mobile-diagnostic/IOS-SIDELOAD.md)

## Native change review

No native dependency changes are planned. This is a review expectation, never an exception to security checks. The [prior build log](https://github.com/arobfifty2/pidoors-mobile/actions/runs/49183485321) supplies 108 installed root Pod names and versions. The four release fingerprints in m4-baseline.json were taken from lock-integrity-verified npm ARM64 release archives, as recorded in [#8](https://github.com/arobfifty2/pidoors-mobile/pull/8). Those four are distinct from the ExpoModulesJSI source build and the React, ReactNativeDependencies and hermesvm frameworks for which this comparison has names only.

1. On a checkout of the approved candidate, confirm the workflow, inspector pin, baseline and comparison code independently of any downloaded evidence. In particular, confirm the baseline against the cited sources. Never run a script supplied inside an evidence archive.
2. After an authorized run, take the seven **builder-generated** files and SHA256SUMS from the separate Lab-evidence ZIP, using an empty directory. They describe what the builder claims. They are unsigned. From the repository root with Python 3.11 or newer, run the following, supplying the extracted evidence folder and approved full SHA.

```powershell
py -3.11 -I review/m4/compare.py C:\Review\Evidence APPROVED_40_CHARACTER_SHA
```

3. Review all deviations. Compare the 515 locked JavaScript entries, platform-specific packages, root Pod versions, subspecs, spec checksums, toolchain and SBOM. The baseline collapses subspecs to their root, so inspect exact subspec differences manually. For an intentional change, record its owner, dependency chain, purpose, locked source, verification against independently obtained release bytes where available, effect on permissions and expected new fingerprints. Require a separate reviewed baseline update. Do not adopt a candidate hash as its own reference.
4. **Independent runner verification** means separate Ubuntu retrieval and rehashing of the same ZIP and IPA, offline static inspection and ClamAV coverage using pinned code. Compare the observed app and framework hashes, paths, IDs, declared permissions and actual scan coverage against the builder evidence. Human review must reconcile every finding, including previously explained Expo flags. An unrecognized framework can stop packaging before evidence upload. Resolve it via review, never by weakening checks. Missing evidence or a scanner failure is a hold.
5. The jobs share GitHub infrastructure and the candidate workflow. They do not establish a trusted rebuild or signed provenance. Record the run, attempt, commit, artifact IDs, SHA-256 values, unresolved items and an explicit human decision. Never use a comparison tool exit code as permission to install. No historical Firefox warning is resolved by this process.

## Local regression checks

Use npm ci, npm test and npm run typecheck from prototypes/mobile-diagnostic. In each of prototypes/mobile-diagnostic/scripts and review/m4 run python -B -m unittest. Separately use the pinned inspector checkout and PR #2 offline peripheral tests. Interface previews use a web renderer with a fake adapter, without a native build or a physical radio.
