# Remaining release gates

Version code 5, 25 December 2026. The [generated report](RELEASE_READINESS.md) lists 34 passing checks and six open release gates. Historical results never approve a new binary.

## Completed local implementation

Version 5 includes the demo eligibility fix and retains the corrected subscription disclosures in all 19 locale variants. All 124 Android host tests passed. Debug, QA and production lint have zero errors. Production lint has 42 warnings. Technical checks passed for 19 listing drafts and 171 selected localized visual exports. Newly generated host captures were kept separately from the selected artwork.

The [first Fire batch](../artifacts/fire-v5-batch-20261225.json) passed six native cases, 15 smoke cases, language and privacy settings, both large-text orientations and offline process recovery. After a picker timeout and USB disconnection, the [resumed run](../artifacts/fire-v5-resume-20261225.json) passed all 11 document checks and normal, notifications-blocked and forced-idle timers. The tool suite includes the [Fire navigation check](../artifacts/fire-navigation-locales.json). Independent [owner checks](../artifacts/fire-v5-recovery-20261225.json) matched the original APK and five files against their protected references before and after the resumed run.

The production billing APK is signed with the original permanent publisher identity. Independent inspection verifies version, production DEX constants/key/HTTPS binding, receivers, assets, signature, payload and 16 KB alignment. The production-compiled verifier passes 13 lifecycle fixtures and live signed-denial/account-binding checks. No replacement key, paid service, production purchase, public submission or website deployment was created.

## Required approvals and integration evidence

| Gate | Completed work | Still required |
| --- | --- | --- |
| Language and UI approval | 114 navigation label checks on the Fire, complete technical app resources and localized host artwork for 19 variants; exact voice dictionaries and runtime resource checks | Native review of UI, privacy/subscription wording, pronunciation and announcements; broader natural-language/provider behavior; final physical layout approval |
| Amazon billing lifecycle | Platform integration, Free-plan verifiers, compiled contracts, historical genuine monthly and annual LAT grant/restore; live signed denial and wrong-account checks pass on 25 December | Actual annual expiry, lifetime purchase and remaining renewal/refund/fulfilment matrix; complete production-profile acceptance. Case 22703564641 still shows pending Amazon action on 25 December. Our 4 December follow-up is still the latest message. See the [case observation](../artifacts/amazon-case-check-20261225.json) |
| Physical device matrix | Version 5 native/core, settings, large text, offline, documents and timers passed. In two forced idle windows the second alert was handled only after 478.6 seconds | Finish screen reader, microphone/TTS/camera/OCR, natural idle, sustained quota delays, reboot, clock and other device checks; isolated QA does not approve the exact production-signed APK |
| Privacy and licensing | Publisher O. Bankole and public support details supplied; notices, dependency inventory, deletion and disclosures implemented. [Signed APK checks and verifier retention review](PRIVACY_REVIEW.md) | Publisher approval of legal/privacy/licensing obligations, service operation/retention and final commercial terms |
| Publisher release and recovery | Original key reused. Java and Windows verified the protected [PKCS#12 recovery copy](PUBLISHER_SIGNING.md) on a separate local disk | Save the password independently, verify on a second trusted computer and test the exact production APK on safe hardware. Never remove inaccessible-profile data to bypass a signing conflict |
| Final store and website | 19 local listing drafts; 12 offered descriptions and 88 saved images across 8 artwork locales verified; signed production v4 retained as Not Submitted and downloaded back with identical bytes; GitHub support/privacy links and 19 localized homepages and help pages plus additional English/French pages (58 local pages verified on desktop and phone) | Upload and read back the new version 5 candidate after verification. Review 12 auto-selected tablet models; six newer Alexa variants require API 36 and remain excluded. Verify testing-instruction persistence, native/legal/commercial approvals, translation of remaining feature pages and the full privacy policy, questionnaire and final export declaration. No public review submission occurred |

## Fire data boundary

On 24 December the Fire reconnected. The [new observations](DEVICE_QA.md) include 15 passing cases, TTS playback and an open-editor rotation check, plus a demo eligibility defect. Production replacement is still unsafe across both profiles.

On 23 December Windows and ADB did not detect a Fire during the preflight attempt. No installation or device test was performed in that attempt. The December 4 device report remains historical evidence. The updated read-only preflight rejects incomplete profile or package lists, checks each private path against its own profile and requires recovery evidence before treating a matching signature as safe. Four new host tests cover these safeguards. They do not establish device recovery.

Read-only checks found the original APK registered only in profile 10, with owner storage unavailable. The byte-matched original APK was re-registered for owner profile 0 without any uninstall. Its empty storage was recovered from the retained encrypted backup after native SQLite validation; all five files were read back exactly. See `artifacts/fire-owner-recovery-20261203.json`. Profile 10 was not modified, and Android-managed permissions are not verified by file recovery.

The snapshot guard now refuses unreadable or empty storage rather than treating an empty comparison as preservation evidence. Subsequent QA snapshots start from the verified recovered owner files. Both original registrations remain in place. Profile 10 is unavailable for verified recovery, and its signing certificate differs from the production candidate. `artifacts/production-device-preflight.json` therefore rejects an in-place update; exact production installation remains blocked.

Public submission is conditional on all required checks passing. No source commit, local resource pass, host render, signed binary or isolated QA result waives the remaining gates. Keep the verifier on Workers Free, retain protected recovery/signing material outside Git, and do not publish the app or website while the preflight remains false.
