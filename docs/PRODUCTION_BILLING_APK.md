# Production billing candidate

The production candidate is built separately from the ordinary billing-disabled development APK and the private LAT APK. It enables Amazon purchases with the existing production HTTPS verifier and its distinct public verification key. Building it does not activate a service, change any Amazon catalog, install an app or authorize public submission.

## Build and verify

Run from the repository root in Windows PowerShell:

```powershell
./tools/prepare_production_candidate.ps1
python tools/production_candidate_evidence.py
```

The build uses the pinned project dependencies; missing cached dependencies may be downloaded from the configured repositories. Add `-Offline` once the cache is complete. `-UnsignedOnly` prepares and checks an unsigned binary when the permanent signing material is unavailable; that result cannot pass the signed-candidate readiness check.

Outputs are isolated under `build/production-candidate/`. The signed file is `DishNest-0.1.0-production.apk`. The normal debug, release, QA and private LAT outputs are retained. `artifacts/production-candidate.json` records hashes, exact production bindings, permanent publisher certificate, packaged notice/authentication assets, receiver presence, lint, APK/native alignment and the unchanged normal-build evidence. The production-compiled receipt verifier itself is exercised by the cross-runtime lifecycle fixtures and a live signed negative receipt from the existing production service. These requests use disposable invalid identifiers and cannot make a purchase. Independent verification repeats the APK checks and rejects changed inputs or output files.

The controller reuses the permanent `dishnest-release` identity. It never creates another key. Credentials are decrypted only in the signing process and passed to the signing tool through temporary environment variables, then removed/restored in `finally`. Neither credentials nor private billing keys enter Gradle arguments, the app, a source archive or Git.

The original protected publisher folder was found under Windows desktop app redirection:

`%LOCALAPPDATA%/Packages/OpenAI.Codex_2p2nqsd0c76g0/LocalCache/Local/DishNest/publisher-private`

The controller checks the original ordinary location first, then this redirected location, and requires the restrictive signing ACL. An explicit `-PublisherPrivatePath` can select a restored protected folder. This discovery does not establish a portable recovery backup: the DPAPI credential remains tied to the existing Windows account and machine.

## Release boundary

The candidate uses the already deployed verifier on Workers Free. The preparation script contains no deployment, account-plan change, paid binding, device command or submission command. Historical Free-plan evidence is a prerequisite; the script cannot inspect or lock the provider account's current plan. Live negative-receipt checks establish signed denial and account binding, not successful paid purchases or account quota recovery.

The APK remains a **candidate**, even when its build, lint and signature pass. Actual purchase lifecycle testing, exact production APK hardware QA, signing recovery, language review, privacy/licensing and final store checks remain separate requirements. `python tools/submission_readiness.py --strict` must pass before submission. Existing data must not be removed to install this differently signed package without a fresh verified recovery plan.

`tools/package_deliverables.py` includes a current signed production candidate with an explicit `production_ready: false` label. It refuses stale candidate evidence and retains separate names for development, QA and LAT artifacts so that a working build cannot silently become a release approval.

## Version 5 candidate (25 December 2026)

The signed version 5 APK at `build/production-candidate/DishNest-0.1.0-production.apk` has SHA-256 `46a819caeadb7a84a91d7147ee4daa80dcc181844be85868209da6f0843899d5`. The existing publisher certificate matched. Independent checks passed for production billing configuration, DEX, payload, signature, alignment, 13 compiled lifecycle fixtures and the live signed denial. Release lint recorded 42 warnings and zero errors. See [candidate evidence](../artifacts/production-candidate.json).

Device QA uses a separate package. The signed candidate still needs a safe hardware test and a new Amazon draft upload with byte-for-byte readback. The live denial does not prove a purchase, expiry or refund. Preserve the original app in both profiles.

## Version 4 draft and prior Fire installation boundary

The current December product/localization revision uses version code 4, including corrected authored subscription disclosures. Binary inspection checks the packaged version against Gradle inputs in addition to the permanent certificate and production billing constants. `python tools/check_production_device_compatibility.py` performs only read-only APK/certificate/profile queries and emits `artifacts/production-device-preflight.json`. It never installs or removes an app. USB debugging was authorized on 4 December and all isolated version-4 QA stages passed; the fresh production preflight still rejects replacement because the ordinary app is installed in two profiles under a different certificate.

The production APK was uploaded to the Amazon draft on 4 December and downloaded back with the same SHA-256. Its release-track status is Not Submitted. Amazon reads minimum SDK 26 and target SDK 35 and auto-selects 12 tablet models. Six newer Alexa tablet variants remain excluded: [Amazon's compatibility requirements](https://developer.amazon.com/docs/app-submission/device-filtering-and-compatibility#fire-os-and-android-api-levels) require target API 36 for Fire OS 16. An API-36 update and compatibility testing are required before enabling those models. No unsupported device was manually enabled. The testing-instructions field did not persist across reload/navigation; the corrected local text and live form are prepared, but final saving must be verified before submission. Export certification remains unchecked.

The current Fire's ordinary app is present in two profiles. Only the owner profile is available, and the ordinary signing certificate differs from the publisher certificate. A global uninstall would affect both profiles. Keep both ordinary installations intact; isolated QA results cannot substitute for an exact production APK device pass. The inaccessible profile needs a verified recovery path before replacement is safe.

The version-code-4 production lint run has zero errors and 64 visible warnings. These include pinned dependency/toolchain update suggestions, typography/KTX/style suggestions and an Indonesian legacy-qualifier warning. API-28 runtime and packaged-resource tests require `values-in` while app/system selection uses the canonical `id` tag. Amazon APKs include all locale resources; the Play app-bundle locale-download warning does not establish a missing APK language. No warning baseline or translation suppression was introduced. Broader platform upgrades and native-language review remain separate work.
