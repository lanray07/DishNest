# DishNest

Native Kotlin / Jetpack Compose kitchen companion for Android and intended Fire tablet targets. This repository contains a functional **development preview**, not a submission-ready commercial release.

## Run

Open this folder in Android Studio, select Java 17, install Android SDK 35, and set `sdk.dir` in an untracked `local.properties`. On Windows:

```powershell
.\gradlew.bat :app:assembleDebug
.\gradlew.bat :app:testDebugUnitTest
.\gradlew.bat :app:assembleRelease :app:lintDebug
```

The debug APK is installable. Build `:app:assembleQa :app:assembleQaAndroidTest` for the separate DishNest QA package used by [Fire QA](docs/DEVICE_QA.md). Ordinary release output is unsigned and billing-disabled. The separate [production billing build](docs/PRODUCTION_BILLING_APK.md) reuses the existing protected publisher key, targets the production verifier and preserves the ordinary/QA/LAT outputs. Its preparation does not approve submission or install it over your app. No signing secrets or developer keys are committed. Core features require Android API 26 or later, no mandatory Google Play Services, and no account.

## Try the app

The first launch is an empty kitchen backed by Room. Save your own recipe, or explicitly choose **Explore a demo kitchen**. Demo content is never silently inserted.

1. Add or edit a recipe with ingredients and one method step per line. Add photos, collections, favourites and personal notes.
2. Assign recipes and servings in the weekly planner. Copy a week, use a template or generate seven dinners from saved recipes.
3. Generate a shopping list. Compatible quantities are combined and compatible pantry quantities deducted. Manual shopping items are preserved when rebuilding.
4. Add pantry quantities and optional check dates. Suggestions show matching and missing ingredient names.
5. Open cooking mode for large steps, TTS, push-to-talk and multiple persistent timers. Touch controls work when speech recognition is unavailable.
6. Import pasted text, permitted public Recipe JSON-LD pages, or an English recipe photo. Every import opens an editable review screen.
7. Export JSON or text in Settings. JSON backups omit photos; the ZIP backup includes privately stored photos (64 MB total limit). Both exclude timers and purchase records. Backup v2 includes named plans and selection; legacy v1 backups migrate to the default plan. Room schema v1 upgrades transactionally to v2 without discarding recipes, notes, meals or templates. Import validates every record and restores only into an empty kitchen under a database transaction.

## Layout

- `domain/`: typed models, ingredient parser, conversions, shopping engine, deterministic planner, voice parser.
- `data/`: Room entities/DAO/converters, validated backup format, recipe metadata extraction, explicit demo fixtures.
- `platform/`: Android timers and notifications, speech/TTS, Amazon purchasing and signed entitlement verification, bounded image decoding, optional local aggregate usage counters.
- `billing-server/`: local Node receipt-verification service, signed responses, policy/HTTP tests and explicitly labelled App Tester fixtures.
- `ui/`: adaptive navigation, dashboard, recipe CRUD, planner, shopping, pantry, cooking, import and settings.
- `tools/`: localisation extraction/validation and optional translation-service client, asset rendering, screenshot composition, static website generation.
- `marketing/`: original assets, source screenshot captions, listing draft and screenshot manifests.
- `website/`: 24 static English/French draft pages; local-only, noindex until an approved origin and release are configured.

## Verification and limitations

See [docs/RELEASE_READINESS.md](docs/RELEASE_READINESS.md) for the current scope, evidence and outstanding work. `artifacts/` contains logs, APK copies and real Compose screen renders. JVM screen renders are useful layout and interaction evidence. Physical Fire evidence is recorded in `artifacts/fire-device-qa.json`, with separate background-alarm probe evidence. QA uses `com.dishnest.app.qa` (DishNest QA) and leaves the ordinary app intact. Read [docs/DEVICE_QA.md](docs/DEVICE_QA.md) for the exact covered and pending cases.

Billing uses Amazon Appstore SDK 3.0.9 with purchase initiation, restoration, account checks, pending approval handling, signed receipt verification, expiry/cancellation handling, bounded offline caching and acknowledgement after durable verification. The Amazon catalog and separate approved Workers Free verifiers are configured. The default development APK keeps purchases disabled; production and private LAT candidates have distinct verified bindings and filenames. See [production preparation](docs/PRODUCTION_BILLING_APK.md) and [Amazon billing](docs/AMAZON_BILLING.md). Actual annual expiry/lifetime LAT and broader release checks remain pending; local fixture tests are not purchase evidence. Further commercial feature scope remains in the readiness report.

Nineteen locale variants cover 380 translatable string resources and recipe-count plurals. `python tools/localize.py --strict` checks resource coverage, placeholders and plural categories; release approval is a separate field. Native review, broader natural-language voice grammar, final console approval and remaining website localization are tracked in [localisation/REVIEW.md](localisation/REVIEW.md). URL imports check robots policies on each destination with bounded responses and redirects; disallowed or unavailable policies stop automatic imports. Site access permission and copying rights still need individual review.

Public app copy alone was used for draft translation, never private recipes. The bootstrap navigation generator now preserves existing resource files.

No public deployment or store submission has been performed.

## Supporting tools

Generate the local website and listing text, then keep the loopback server running in a separate terminal. This serves files locally; it does not deploy them:

```powershell
python -m pip install -r tools/requirements.txt
python tools/build_website.py
python tools/export_store_listing.py
python -m http.server 8765 --bind 127.0.0.1 --directory website
```

To reproduce the complete local verification and resolved dependency evidence, use another terminal:

```powershell
python tools/compile_readiness_resources.py
python tools/localize.py --strict
python tools/build_evidence.py --begin
.\gradlew.bat --no-daemon --init-script tools/dependency-inventory.init.gradle :app:testDebugUnitTest :app:lintDebug :app:lintQa :app:assembleDebug :app:assembleRelease :app:assembleQa :app:assembleQaAndroidTest :app:writeRuntimeInventory > artifacts/delivery-verification.log 2>&1
node --test --test-reporter=junit billing-server/*.test.mjs > artifacts/billing-server-tests.xml
node tools/verify_billing_contract.mjs
python tools/dependency_inventory.py --fetch-metadata
python tools/build_evidence.py --record
python tools/local_settings_evidence.py
python tools/validate_native_alignment.py
.\tools\validate_apks.ps1
node tools/verify_website.cjs
python tools/website_evidence.py
python -m unittest discover -s tools -p test_website_evidence.py
python tools/validate_assets.py
python tools/submission_readiness.py
python tools/readiness_report.py
python tools/package_deliverables.py
```

The cross-runtime check uses temporary fixture keys/receipts and the actual compiled Kotlin verifier; it does not call Amazon or grant an app entitlement. The source archive excludes development keys, environment secrets, caches and build directories. The preflight intentionally remains not submission-ready while publisher setup, hardware and scope approvals are missing. Packaging rejects stale Android or website evidence; website checks cover all 12 pages at desktop and phone sizes and bind their results to exact source hashes. The paste-ready listing must match its JSON source.

Open `http://127.0.0.1:8765` during website verification. Configure `DISHNEST_NODE_MODULES` and optionally `DISHNEST_BROWSER_EXECUTABLE` for your installed Playwright runtime; use `DISHNEST_QA_DIR` for screenshots outside the repository. Stop the loopback server after verification. The local site generates twelve pages each in English and French. The French copy is a draft pending native review. Run `python tools/build_website.py` to regenerate both versions.

Publisher signing is optional and reads `DISHNEST_KEYSTORE`, `DISHNEST_KEY_ALIAS`, `DISHNEST_STORE_PASSWORD`, and `DISHNEST_KEY_PASSWORD` from the process environment. Provide all four or none; keep the publisher keystore outside this repository. With none, release remains unsigned. Signing does not upload or submit anything. The local deliverable pipeline requires an unsigned verification build and current input/output hashes (`python tools/build_evidence.py --begin` immediately before the full Gradle build, then `--record` after success). Run `python tools/build_evidence.py` to reject stale evidence. Source pushes are authorized; app deployment is not authorized, and store submission is conditionally authorized only after every required readiness gate passes.

Local Fire/device smoke instructions and the exact tested APK checksum are in [docs/DEVICE_QA.md](docs/DEVICE_QA.md). Keep the device unlocked during UI tests; the tool resets only disposable QA fixtures and leaves the ordinary app's kitchen intact. Generated APKs/source archives and private development configuration remain local and are not committed to Git.

Additional scope: named active plans, Premium combined-plan shopping, optional daily pantry check-date reminders, an adjustable OCR crop preview, and audio-focus-aware narration. Reminder delivery is approximate and subject to device power/notification settings. The QA variant always disables purchases; its instrumentation resets only its disposable kitchen.

Amazon console preparation: descriptions, search terms, category, free installation with Premium upgrades, support details, all-region adult audience, rating questionnaire and draft assets have been entered. See [saved copy](marketing/listing-en-US.txt). Private LAT builds have been uploaded and submitted with the publisher's specific certification. Public submission remains on hold; privacy, export certification for the eventual public submission and all required release gates remain separate.

Listing localization: the console has saved description drafts for en-US, en-GB, de-DE, es-ES, fr-FR, it-IT, nl-NL, pl-PL, pt-BR, pt-PT, ja-JP and sv-SE. All twelve were checked against their local JSON source after a reload, including titles, descriptions, feature bullets and search terms; Japanese pronunciation is saved too. Arabic and Hindi description slots are not offered. Refreshed local visual drafts cover all 19 app locales: 152 tablet screenshots and 19 promotional images with actual translated Compose screens, sample recipes and captions. Amazon artwork upload slots cover eight of those locales; see [upload evidence](marketing/amazon-artwork-uploads.json) and [visual manifest](marketing/screenshots/localized/manifest.json). Native-language and final hardware approval remain pending. App resource coverage and the console's supported-app-language declaration are separate from translated listing copy. Run `python tools/export_store_listing.py` and `python tools/validate_assets.py` to refresh and validate every local listing.

To reproduce localized visual drafts, run `python tools/prepare_visual_copy.py`, the `LocalizedScreenshotsTest` host suite, then `python tools/prepare_visual_renderer.py`. Serve only `build/visual-localization` on loopback and use the visible Export PNG links in its browser UI. It shapes Arabic and Hindi text and exports exact store dimensions independently of viewport scaling. Run `python tools/verify_visual_localization.py` after recording the export manifest. Sample translations are test-only; no user recipes or databases are translated or uploaded. Host captures are not physical-device screenshots or release approval.

The visual export manifest binds every PNG to its exact icon, renderer, captions and Compose capture. In the Amazon console, wait until image validation finishes and the saved thumbnail appears before editing another asset or changing locale. A completed file picker is not a completed upload. Reload and verify all eight screenshots, both icon sizes and the promotional image for each offered artwork locale before recording persisted upload evidence.

### Local language and usage preferences

Settings offers 19 translated app languages or the device language. Android 13 and later use the system per-app language selection; older versions persist the choice locally. Recipes and canonical dates are not translated or rewritten. Receivers and success/error messages use the selected language too. Japanese, Korean, Simplified and Traditional Chinese, Turkish, Indonesian and Swedish are included. Native-language reviews remain pending.

Usage counts stay off by default and have no network destination. Re-selecting enabled consent preserves the cohort/counters; opting out clears them. First-use, exact day-7/day-30 return and Premium conversion are once per consent period; engagement counts saturate at the integer limit. Premium conversion requires a successful purchase callback followed by verified access in the production profile; restore, sandbox and LAT do not count as a paid conversion. The trial event is reserved and not emitted because no trial is configured. No identifiers or recipe content are stored in usage counters. These local counts are not a revenue dashboard or a claim of tested production billing.

The usage switch exposes its translated accessible name. A real host regression failed before that fix and passed afterward. Six current-APK Fire settings checks pass: French/Arabic cold-start persistence, localized dialog cancellation, unchanged QA kitchen during language changes, device-language reset, opt-in persistence, and deletion-driven opt-out reflected by the actual switch. Its accessible name was observed in English, French and Arabic. `python tools/run_fire_settings_checks.py` repeats these checks only in the disposable QA app, verifies ordinary APK/private-file hashes and restores the language/keep-awake settings. Evidence is `artifacts/fire-settings-qa.json`; full TalkBack, other locales and native-language approval remain separate.

Artwork verification reports `local_assets_passed` separately from `amazon_uploads_match_current_assets`. Refreshing local captures/exports does not rewrite historical upload receipts or imply an Amazon upload. The validator leaves its aggregate result false and exits nonzero while console assets differ; synchronize them only in a separately authorized Amazon session. Native-language, physical-device and release approvals remain false for host artwork.

30 October artwork sync: all seven offered Amazon draft locales were updated, reloaded and checked byte-for-byte against the current 56 screenshots, 14 icons and seven promotional images. Screenshot order is 01–08 in every locale. [Saved browser evidence](artifacts/amazon-artwork-sync-20261030.json) binds the historical receipt, visual manifest and proof screenshot; prior receipts remain in `marketing/history/`. This is draft preparation, not public submission, native-language approval or final hardware artwork approval. Amazon replied on 6 November and requested a short Test 3 launch/restore device log. The [authorized temporary Test 3 session](docs/AMAZON_LAT.md#test-3-support-capture) captured the log and restored the owner APK and data exactly. The redacted log and reply were posted on 12 November. Amazon shows the case as pending its action. The second profile has the original app again, with no verified recovery of its prior data.

The host settings proof is reproducible with `python tools/local_settings_evidence.py` after the complete build/provenance command above. It requires all ten named language/privacy cases, fresh French/Arabic captures and exact current build hashes; `--verify` rejects stale evidence. Kitchen deletion immediately opts out of local counts, and the settings switch observes the canonical preference instead of retaining stale UI state. This does not replace Fire or production-purchase QA.

The later 30 October accessibility build has separate current evidence in `artifacts/fire-accessibility-readiness-20261030.json`. Its ordinary app was neither launched nor replaced. Normal, blocked-notification and forced-idle timer probes pass on this APK. The 12 November rerun passed all 11 document-provider checks on the same QA APK. See `artifacts/fire-document-qa.json` for current evidence; the 30 October aggregate is historical. The seven broad release categories remain pending, and public submission is held.

### December product continuation

Version code 3 adds system dark mode, seven priority language bundles (19 locale variants total), Unicode/CJK timer and quantity parsing, safer missing-speech-provider behavior and scrollable large-font cooking controls. Local listing copy and screenshot captions have been refreshed; no new Amazon upload or native-language approval is inferred.

The production APK uses the original publisher signing identity. Exact installation on the current Fire is blocked: the old app is installed in two profiles with a different certificate, and only the owner's data can be read. The second profile is unavailable. Testing the disposable `.qa` package preserves both ordinary installations. Do not uninstall the ordinary package until every affected profile has a verified recovery path or a new explicit data-loss decision. Public submission remains on hold.

Owner-profile recovery on 3 December: read-only checks found the original APK registered only in profile 10 and owner storage unreadable. Re-registering the byte-matched original for owner profile 0 did not uninstall either profile; its empty storage was recovered from the retained encrypted backup after native SQLite validation and exact file readback. This does not verify Android-managed permissions or prior profile-10 data. See `artifacts/fire-owner-recovery-20261203.json`. The ordinary app was not launched.

To rebuild the localized marketing drafts after the full host capture suite, run `python tools/author_priority_visual_copy.py`, `python tools/prepare_visual_copy.py`, `python tools/prepare_visual_renderer.py`, then `node tools/export_localized_artwork.cjs`. The exporter uses the existing Playwright runtime and a loopback-only server; set `DISHNEST_NODE_MODULES` and `DISHNEST_BROWSER_EXECUTABLE` if needed. `python tools/validate_assets.py` verifies exact source/copy/export hashes and text limits. Historical Amazon upload receipts are retained separately; generating local drafts does not upload or approve them.

### Version 5 candidate — 25 December 2026

Version 5 protects existing kitchen data by disabling demo loading when the kitchen contains user records. The [signed production build](docs/PRODUCTION_BILLING_APK.md) passed local verification. The public Amazon draft still holds version 4. See the [remaining checks](docs/PENDING_RELEASE_GATES.md) before changing the draft or installing the production package on a Fire.

### Historical version 4 verification — 3 December 2026

Version 4 corrects trial-period translations in both subscription disclosures across all 19 locale variants, with authored-source and runtime regressions. The complete host build passes 123 tests and debug/QA lint. The separately signed production billing APK passes its binary/signature checks, 13 compiled lifecycle fixtures and live signed-denial/account-binding checks, with zero release-lint errors and 64 warnings. It is a candidate, not an approved release.

Twelve Amazon description locales now match the local copy after reload. The eight selected artwork locales, including Japanese, have 88 saved files matched byte-for-byte in the intended order. The current DOM readback and saved-file proof is in [saved artwork evidence](artifacts/amazon-artwork-sync-20261203.json); prior screenshot-based observations remain historical. This closes the saved-artwork gate without approving native language, hardware or legal review.

Amazon case 22703564641 still showed pending Amazon action, with no new reply, on 3 December. USB debugging on the connected Fire is unauthorized. No device app/data was changed in this continuation. Fresh version-4 Fire checks remain pending; 55 of 61 local-tool checks pass and six correctly reject older Fire/core evidence. Public submission stays on hold. See [remaining gates](docs/PENDING_RELEASE_GATES.md).

### Fire QA continuation — 4 December 2026

The exact version-4 QA APK passed native components, 15 smoke cases, six language/privacy checks, large-text portrait/landscape, offline/process recovery, all 11 document-provider checks, and normal/blocked-notification/forced-idle timers. All 61 readiness-tool tests pass without skips. The ordinary APK and five persistent files stayed unchanged; keep-awake was restored. The retained encrypted owner backup restored byte-for-byte in the private QA cache and passed native SQLite integrity; that temporary copy was removed. The second profile and Android-managed recovery remain unverified.

Amazon now retains the signed production v4 APK as **Not Submitted**; its downloaded bytes match the local candidate. Twelve tablet models are auto-selected, while six newer Alexa variants remain excluded pending API-36 support and device review. The corrected testing instructions are prepared locally and in the live form, but backend persistence did not survive reload/navigation. Export certification remains unchecked. Amazon case 22703564641 still has no new reply. No public submission, paid-plan change, production-device replacement or ordinary-data deletion occurred. See [remaining release gates](docs/PENDING_RELEASE_GATES.md) and [Fire batch evidence](artifacts/fire-v4-batch-20261204.json).
