# Product acceptance and release boundaries

## Implemented product scope

Version 5 uses the same demo eligibility rules on Home, in Settings and at the database transaction. Demo loading requires an empty recipe book, pantry, shopping list, template list and meal schedule across all plans. A new host regression test covers each condition. The Fire pantry fixture checks both buttons with an empty recipe book and a nonempty pantry.

The implemented app supports local recipe CRUD, photos, notes, favourites, collections and combined filtering; seven-day planning with four slots, servings, copying, swapping, templates and named plans; pantry-aware shopping consolidation and manual items; reviewed text/JSON-LD import; local English OCR; transactional JSON and photo-inclusive ZIP recovery; cooking steps, optional narration, compatible-provider speech commands and persisted timers.

The December continuation adds system light/dark themes, all 19 priority locale variants, new-language ingredient headings and metric aliases, Unicode decimal normalization, Japanese/Korean/Chinese timer ordering, exact localized voice commands and quantity questions, speech-unavailable fallback without an unnecessary microphone prompt, and large-text cooking navigation that resets scrolling on a step change.

Evidence is generated from executed host tests rather than inferred from this checklist: `ReadinessDataTest`, `FeatureScopeTest`, `RecipeQueryTest`, `VoiceLocalesTest`, `PriorityLocaleTest`, `ThemeUiTest`, `VoiceFallbackUiTest`, `AppLanguagesTest`, `LocalizedScreenshotsTest` and the full current build reports. The isolated Fire QA package is separate from the ordinary app. Its current device results must match the exact APK and instrumentation hashes before being accepted.

Tap assignment satisfies the planner's drag-or-tap interaction requirement. Cloud storage, broader natural-language recognition, additional OCR language models, subscription trials and remote revenue dashboards are optional or deferred; they are not advertised as working. The existing free recovery path remains available to users whose Premium access expires. Offline records do not require paid hosting.

## Not completed by local code tests

- Native-language review, including subscription/privacy wording, pronunciation and accessibility announcements.
- Actual microphone/provider, real-photo OCR, TalkBack and the broader physical-device/reboot/clock/idle matrix.
- Amazon's genuine annual expiry and lifetime purchase lifecycle checks; support case 22703564641 remains the external dependency.
- Exact production-signed APK installation and end-to-end purchases. The ordinary app has a different certificate and exists in two Fire profiles. Only the owner profile is accessible for a verified backup, so neither installation may be removed for this session.
- Portable recovery of the original publisher key, publisher legal/privacy/licensing approval, supported-device approval and final review submission. The production v4 APK was uploaded only to an unpublished draft and downloaded back byte-for-byte on 4 December; testing-instruction persistence remains unverified. Six newer Alexa tablets require API 36 and remain excluded from the API-35 candidate. Twelve descriptions and eight artwork sets were synchronized on 3 December; native and commercial/legal approval remain separate.

Local resource completeness, successful host tests, a signed production candidate and Free-plan verifier operation are narrow checks. They do not establish release approval. Public submission remains on hold until every required gate passes.
