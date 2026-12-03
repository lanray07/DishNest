# Remaining release gates

Current revision: version code 4, 3 December 2026. The generated results in `artifacts/submission-readiness.json` and `RELEASE_READINESS.md` are authoritative for exact current hashes. Older observations remain in Git history; they do not approve new binaries. The saved-artwork gate now passes; the remaining six broad categories below still contain required checks.

## Completed local implementation

System dark mode, all 19 priority locale variants, new-language import/quantity/voice grammar, missing-speech-provider fallback and large-text cooking navigation are implemented. Version 4 corrects subscription disclosures that translated a trial as a court hearing. Both runtime disclosure keys use the authored 19-locale source and have regression checks. The full host suite passes 123 tests. Debug and QA lint have zero errors; production release lint has zero errors and 64 visible warnings. Nineteen local listing drafts and 171 genuine localized screenshot/promotional exports pass technical validation.

`artifacts/core-product-qa.json` retains the version-3 implementation observation; its current-source verifier correctly rejects it for version 4. The final local-tool run executes 61 tests: 55 pass and six reject stale Fire/core evidence. None is skipped or relabelled as a pass. Fresh native/core, settings, layout, offline, document and timer probes require USB-debugging authorization. See `artifacts/fire-access-20261203.json`. Cloud sync, trials, additional OCR models and remote revenue dashboards are optional or deferred and are not advertised as implemented.

The production billing APK is signed with the original permanent publisher identity. Independent inspection verifies version, production DEX constants/key/HTTPS binding, receivers, assets, signature, payload and 16 KB alignment. The production-compiled verifier passes 13 lifecycle fixtures and live signed-denial/account-binding checks. No replacement key, paid service, production purchase, public submission or website deployment was created.

## Required approvals and integration evidence

| Gate | Completed work | Still required |
| --- | --- | --- |
| Language and UI approval | Complete technical app resources and localized host artwork for 19 variants; exact voice dictionaries and runtime resource checks | Native review of UI, privacy/subscription wording, pronunciation and announcements; broader natural-language/provider behavior; final physical layout approval |
| Amazon billing lifecycle | Platform integration, Free-plan verifiers, compiled contracts, historical genuine monthly and annual LAT grant/restore | Actual annual expiry, lifetime purchase and remaining renewal/refund/fulfilment matrix; complete production-profile acceptance. Case 22703564641 was last observed pending Amazon action on 3 December; no new lifecycle success is inferred |
| Physical device matrix | Version-3 isolated QA reports and recovery evidence retained; version-4 host regressions pass | Authorize USB debugging and rerun the exact version-4 QA APK; finish TalkBack, real microphone/TTS/camera/OCR, natural idle/quotas/reboot/clock and other devices |
| Privacy and licensing | Publisher O. Bankole and public support details supplied; notices, dependency inventory, deletion and disclosures implemented | Publisher approval of legal/privacy/licensing obligations, service operation/retention and final commercial terms |
| Publisher release and recovery | Original protected key found and reused; signed production candidate prepared | Portable key recovery and exact production APK hardware testing. Never remove inaccessible-profile data to bypass a signing conflict |
| Final store and website | 19 local listing drafts; 12 offered description locales verified after reload; all 88 saved images across 8 artwork locales matched byte-for-byte and in order; GitHub support/privacy links and English/French site drafts | Final signed upload, native/legal/commercial approvals, remaining site localization, questionnaire and export declarations. Japanese and Swedish descriptions and Japanese artwork are now included. The console offers 13 app-language families; Turkish/Indonesian/Swedish declaration choices are unavailable |

## Fire data boundary

Read-only checks found the original APK registered only in profile 10, with owner storage unavailable. The byte-matched original APK was re-registered for owner profile 0 without any uninstall. Its empty storage was recovered from the retained encrypted backup after native SQLite validation; all five files were read back exactly. See `artifacts/fire-owner-recovery-20261203.json`. Profile 10 was not modified, and Android-managed permissions are not verified by file recovery.

The snapshot guard now refuses unreadable or empty storage rather than treating an empty comparison as preservation evidence. Subsequent QA snapshots start from the verified recovered owner files. Both original registrations remain in place. Profile 10 is unavailable for verified recovery, and its signing certificate differs from the production candidate. `artifacts/production-device-preflight.json` therefore rejects an in-place update; exact production installation remains blocked.

Public submission is conditional on all required checks passing. No source commit, local resource pass, host render, signed binary or isolated QA result waives the remaining gates. Keep the verifier on Workers Free, retain protected recovery/signing material outside Git, and do not publish the app or website while the preflight remains false.
