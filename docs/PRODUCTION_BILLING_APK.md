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
