"""Evidence-based local preflight. Does not publish, upload, sign or deploy."""
import argparse,json,xml.etree.ElementTree as ET
from datetime import datetime,timezone
from pathlib import Path
from build_evidence import verify as verify_build, digest
from voice_examples import verify as verify_voice_examples
from website_evidence import verify as verify_website
from verify_packaged_notices import verify as verify_notices
from fire_doze_evidence import verify as verify_doze
from fire_offline_evidence import verify as verify_offline
from fire_layout_evidence import verify as verify_layout
from fire_document_evidence import verify as verify_documents
from fire_settings_evidence import verify as verify_fire_settings
from production_privacy import verify as verify_production_privacy
from production_candidate_evidence import verify as verify_production_candidate
from product_scope_evidence import verify as verify_core_product
ROOT=Path(__file__).resolve().parents[1]
checks=[]
def check(name,passed,evidence,remaining=''):
    checks.append({'check':name,'status':'passed' if passed else 'pending','evidence':evidence,'remaining':remaining if not passed else ''})
def read_json(path):
    file=ROOT/path
    return json.loads(file.read_text(encoding='utf-8-sig')) if file.exists() else {}

lint=ROOT/'app/build/reports/lint-results-debug.xml'
issues=ET.parse(lint).getroot().findall('issue') if lint.exists() else []
errors=[i for i in issues if i.get('severity') in ['Error','Fatal']]
check('Android lint',lint.exists() and not errors,str(lint.relative_to(ROOT)),f'{len(errors)} errors; rerun lint on current sources')
qa_lint=ROOT/'app/build/reports/lint-results-qa.xml'
qa_errors=[i for i in ET.parse(qa_lint).getroot().findall('issue') if i.get('severity') in ['Error','Fatal']] if qa_lint.exists() else []
check('Isolated QA lint',qa_lint.exists() and not qa_errors,str(qa_lint.relative_to(ROOT)),'Run QA lint for the exact instrumentation target')
suites=[ET.parse(p).getroot() for p in (ROOT/'app/build/test-results/testDebugUnitTest').glob('TEST-*.xml')]
tests=sum(int(n.get('tests',0)) for n in suites);failures=sum(int(n.get('failures',0))+int(n.get('errors',0)) for n in suites)
check('Host Android tests',bool(suites) and tests>0 and failures==0,'app/build/test-results/testDebugUnitTest',f'{tests} tests, {failures} failures/errors')
for suffix, name in [('ReadinessDataTest', 'Restore, photo archive and planner data policies'), ('VoiceLocalesTest', 'Target-locale voice command grammar'), ('RecipeQueryTest', 'Combined recipe filters'), ('FeatureScopeTest', 'Named plans, schema migration and reminder/timer policies')]:
    selected = [suite for suite in suites if suite.get('name', '').endswith(suffix)]
    passed = bool(selected) and all(int(s.get('tests', 0)) > 0 and int(s.get('failures', 0)) + int(s.get('errors', 0)) == 0 for s in selected)
    evidence = f'app/build/test-results/testDebugUnitTest/TEST-com.dishnest.app.{suffix}.xml'
    instructions = 'Run the current complete host test suite'
    if suffix == 'VoiceLocalesTest':
        passed = passed and verify_voice_examples()
        evidence += '; artifacts/voice-example-checks.json'
        instructions += ' and python tools/voice_examples.py after building the production candidate'
    check(name, passed, evidence, instructions)
for suffix, count, name in [('ThemeUiTest', 3, 'System light and dark mode'),
                            ('PriorityLocaleTest', 4, 'Priority-language cooking and quantity grammar'),
                            ('VoiceFallbackUiTest', 2, 'Missing voice provider and large-text cooking')]:
    selected = [suite for suite in suites if suite.get('name', '').endswith('.' + suffix)]
    passed = verify_build() and len(selected) == 1 and int(selected[0].get('tests', 0)) >= count and all(
        int(selected[0].get(k, 0)) == 0 for k in ('failures', 'errors', 'skipped'))
    check(name, passed, f'app/build/test-results/testDebugUnitTest/TEST-com.dishnest.app.{suffix}.xml',
          'Run the current full host suite; native and hardware approval remain separate')
from local_settings_evidence import verify as verify_settings
check('Local language picker and privacy controls',verify_settings(),'artifacts/local-settings-qa.json','Run the complete host suite, record build provenance and run tools/local_settings_evidence.py')
check('Fire language picker and privacy controls',verify_fire_settings(read_json('artifacts/fire-settings-qa.json')),'artifacts/fire-settings-qa.json','Verify French/Arabic cold language persistence, translated accessible usage labels, device-language reset and real QA deletion/consent UI; preserve ordinary app data and restore settings')
visual=read_json('artifacts/visual-localization.json')
visual_proof_path=read_json('marketing/amazon-artwork-uploads.json').get('console_proof','artifacts/amazon-artwork-sync-20261030.json')
visual_current=all((ROOT/path).is_file() and visual.get(key)==digest(ROOT/path) for key,path in [
    ('validator_sha256','tools/verify_visual_localization.py'),
    ('manifest_sha256','marketing/screenshots/localized/manifest.json'),
    ('upload_history_sha256','marketing/amazon-artwork-uploads.json'),
    ('amazon_saved_console_proof_sha256',visual_proof_path)])
check('Saved localized Amazon artwork matches selected exports',visual_current and visual.get('passed') is True and visual.get('amazon_saved_console_proof_current') is True and visual.get('amazon_uploads_match_current_assets') is True,'artifacts/visual-localization.json; '+visual_proof_path,'Verify local assets, upload intended draft artwork and bind reloaded saved bytes/order to the exact manifest and console observation; this does not approve final artwork')
locales=read_json('localisation/validation.json')
check('Evidence matches current build',verify_build(),'artifacts/build-provenance.json','Run full Gradle verification and record the input/output hashes')
check('Locale resource coverage',locales.get('resource_complete') is True,'localisation/validation.json','Missing resources, placeholders or plural categories')
import_suites = [s for s in suites if s.get('name', '').endswith('RecipeWebAccessTest')]
check('Recipe website policy tests',bool(import_suites) and all(int(s.get('tests',0)) >= 7 and int(s.get('skipped',0)) == 0 and int(s.get('failures',0)) + int(s.get('errors',0)) == 0 for s in import_suites),'app/build/test-results/testDebugUnitTest/TEST-com.dishnest.app.RecipeWebAccessTest.xml','Run the bounded import, robots policy and redirect fixture tests')
check('Current desktop and phone website QA',verify_website(),'artifacts/website-verification.json','Run browser verification on all current local pages at both viewport sizes')
check('Native language and full UI approval',locales.get('release_approved') is True,'localisation/REVIEW.md','All 19 locale variants have technical resources; contextual billing wording is authored and checked. Complete native review of remaining interpolations, voice/marketing copy, accessibility announcements and rendered UI.')
server=ROOT/'artifacts/billing-server-tests.xml'
server_xml=ET.parse(server).getroot() if server.exists() else None
server_passed=server_xml is not None and bool(server_xml.findall('.//testcase')) and not server_xml.findall('.//failure') and not server_xml.findall('.//error')
worker=read_json('artifacts/billing-worker.json')
worker_sources=['worker.mjs','verification.mjs','worker.test.mjs','wrangler.json','package-lock.json']
worker_current=worker.get('passed') is True and all((ROOT/'billing-server'/name).is_file() and worker.get('sourceSha256',{}).get(name)==digest(ROOT/'billing-server'/name) for name in worker_sources)
recovery=read_json('artifacts/billing-recovery-fixtures.json')
recovery_sources=['worker.mjs','verification.mjs','recovery.test.mjs','package-lock.json']
recovery_current=recovery.get('passed') is True and recovery.get('fixtureOnly') is True and recovery.get('externalRequests') == 0 and all((ROOT/'billing-server'/name).is_file() and recovery.get('sourceSha256',{}).get(name)==digest(ROOT/'billing-server'/name) for name in recovery_sources)
check('Local receipt-service tests',server_passed and worker_current and recovery_current,'artifacts/billing-server-tests.xml; artifacts/billing-worker.json; artifacts/billing-recovery-fixtures.json','Run npm ci in billing-server, then node --test --test-reporter=junit billing-server/*.test.mjs; Worker and recovery proof must match sources')
live_contract=read_json('artifacts/billing-live-contract.json')
live_paths=['tools/verify_billing_contract.mjs','billing-server/worker.mjs','billing-server/verification.mjs','app/build/tmp/kotlin-classes/debug/com/dishnest/app/platform/EntitlementVerifier.class']
live_current=live_contract.get('passed') is True and all((ROOT/p).is_file() and live_contract.get('sourceSha256',{}).get(p)==digest(ROOT/p) for p in live_paths)
check('Node/Worker/Kotlin signed-receipt contracts',read_json('artifacts/billing-contract.json').get('passed') is True and live_current,'artifacts/billing-contract.json; artifacts/billing-live-contract.json','Verify local signing and live signed inactive responses with compiled Kotlin using node tools/verify_billing_contract.mjs --live')
apk=read_json('artifacts/apk-validation.json');native=read_json('artifacts/native-alignment.json')
apk_paths = {'debug': 'app/build/outputs/apk/debug/app-debug.apk', 'qa': 'app/build/outputs/apk/qa/app-qa.apk', 'release': 'app/build/outputs/apk/release/app-release-unsigned.apk'}
apk_current = all((ROOT/path).is_file() and apk.get(variant,{}).get('sha256') == digest(ROOT/path) for variant,path in apk_paths.items())
native_current = (ROOT/apk_paths['release']).is_file() and native.get('apk_sha256') == digest(ROOT/apk_paths['release'])
check('APK signature and binary alignment',apk_current and native_current and apk.get('debug',{}).get('signatureVerified') is True and apk.get('release',{}).get('zipAlignment16k') is True and native.get('passed') is True and apk.get('qa',{}).get('signatureVerified') is True and apk.get('qa',{}).get('isolatedPackageVerified') is True and apk.get('qa',{}).get('billingDisabled') is True and apk.get('release',{}).get('qaFixtureAbsent') is True,'artifacts/apk-validation.json; artifacts/native-alignment.json','Validate exact output binaries; release signing remains a separate publisher gate')
check('Unconfigured billing build rejection',read_json('artifacts/billing-configuration-guard.json').get('passed') is True,'artifacts/billing-configuration-guard.json','Verify enabled billing rejects missing console authentication key')
check('Incomplete publisher signing rejection',read_json('artifacts/signing-configuration-guard.json').get('passed') is True,'artifacts/signing-configuration-guard.json','Verify partial environment signing configuration is rejected')
production_candidate = read_json('artifacts/production-candidate.json')
check('Production billing APK preparation',production_candidate.get('signed') is True and verify_production_candidate() and verify_production_privacy(),'artifacts/production-candidate.json; artifacts/production-privacy.json','Build/lint in the isolated production tree, sign with the existing permanent key and independently verify exact production bindings, assets, payload, manifest permissions, backup exclusions and alignment; hardware/purchase approval remains separate')
support=read_json('artifacts/amazon-support-request.json').get('latestFollowup', {})
support_status=("The redacted launch and restore log was posted to Amazon on 12 November. The 25 December case check found no Amazon response after our 4 December follow-up. "
                if support.get('delivery', {}).get('attachmentVerifiedInCase') is True else
                "A fresh Appstore-delivered Test 3 launch/restore log is captured privately; Premium remained active and lifetime checkout was disabled. Review and publisher authorization are pending before sharing. "
                if support.get('freshLogCaptured') is True else
                f"Amazon's {support['replyDate']} reply requests a short unfiltered launch/restore log on a compatible Test 3 Fire. "
                if support.get('replyDate') and support.get('caseStatus') == 'In Process: pending Developer action' else '')
check('Amazon catalog and live verification',False,'docs/AMAZON_LAT.md; artifacts/fire-test3-qa.json; artifacts/amazon-support-request.json; artifacts/amazon-case-check-20261225.json; marketing/amazon-premium-console.json',
      'Test 3 annual purchase, zero-cost billing, restart, full-history restore and offline recovery passed. '
      'Annual access was still active after more than 24 hours; natural expiry and lifetime purchase remain unverified. '
      + support_status + 'Complete real renewal/expiry/lifetime/refund/fulfilment and quota recovery before release.')
fire=read_json('artifacts/fire-device-qa.json')
fire_current=fire.get('apkSha256') == digest(ROOT/'app/build/outputs/apk/qa/app-qa.apk') if (ROOT/'app/build/outputs/apk/qa/app-qa.apk').exists() else False
fire_test = ROOT/'app/build/outputs/apk/androidTest/qa/app-qa-androidTest.apk'
fire_current = fire_current and fire.get('packageId') == 'com.dishnest.app.qa' and fire_test.exists() and fire.get('instrumentationApkSha256') == digest(fire_test)
native_fire=read_json('artifacts/fire-native-qa.json')
native_fire_current=all((ROOT/path).is_file() and native_fire.get(key)==digest(ROOT/path) for path,key in [
    ('app/build/outputs/apk/qa/app-qa.apk','apkSha256'),
    ('app/build/outputs/apk/androidTest/qa/app-qa-androidTest.apk','instrumentationApkSha256'),
    ('tools/run_fire_native_checks.py','controllerSha256'), ('tools/fire_data_guard.py','dataGuardSha256')])
native_fire_passed=native_fire_current and native_fire.get('passed') is True and native_fire.get('passedTests',0)>=6 and native_fire.get('installedApksVerified') is True and native_fire.get('ordinaryDataHashesUnchanged') is True
check('Physical Fire native components',native_fire_passed or (fire_current and fire.get('passedTests', fire.get('tests', 0) if fire.get('passed') else 0) >= 4),'artifacts/fire-native-qa.json; artifacts/fire-device-qa.json','Run native SQLite, image/archive, OCR fixture and resource tests on the current APK')
check('Physical Fire instrumentation smoke',fire.get('passed') is True and fire_current,'artifacts/fire-device-qa.json','Native tests passed; unlock the secure Fire display to rerun the UI smoke suite' if fire.get('uiBlocker') else 'Run the native/UI smoke suite on the selected device with the current isolated QA APK')
alarm = read_json('artifacts/fire-background-alarm.json')
check('Background Fire timer after process termination', fire_current and alarm.get('passed') is True and alarm.get('processAbsentAfterKill') is True and alarm.get('installedApksVerified') is True and alarm.get('controllerSha256') == digest(ROOT/'tools/run_fire_alarm_probe.ps1') and alarm.get('notificationHelperSha256') == digest(ROOT/'tools/fire_notification_setting.py') and alarm.get('kitchenPersistencePassed') is True and alarm.get('apkSha256') == fire.get('apkSha256') and alarm.get('instrumentationApkSha256') == fire.get('instrumentationApkSha256'), 'artifacts/fire-background-alarm.json', 'Run the two-process kitchen/timer probe on the exact installed QA app and runner APKs')
check('Forced-idle Fire timer',verify_doze(read_json('artifacts/fire-doze-qa.json')),'artifacts/fire-doze-qa.json','Run the bounded forced-idle probe on the current QA app and runner; verify notification, kitchen persistence, idle restoration and unchanged ordinary data')
blocked=read_json('artifacts/fire-blocked-notifications.json')
blocked_current=(fire_current and blocked.get('passed') is True and blocked.get('installedApksVerified') is True and
    blocked.get('apkSha256')==fire.get('apkSha256') and blocked.get('instrumentationApkSha256')==fire.get('instrumentationApkSha256') and
    blocked.get('controllerSha256')==digest(ROOT/'tools/run_fire_alarm_probe.ps1') and
    blocked.get('notificationHelperSha256')==digest(ROOT/'tools/fire_notification_setting.py') and
    all(blocked.get(key) is True for key in ('notificationsBlocked','notificationSettingRestored','kitchenPersistencePassed','processAbsentAfterKill')))
check('Fire background timer with notifications blocked',blocked_current,'artifacts/fire-blocked-notifications.json','Verify the actual QA notification switch, persisted handled timer and absent notification; restore the switch. A missing Settings hierarchy is not a pass')
check('Fire offline smoke and selected-plan process recovery',verify_offline(read_json('artifacts/fire-offline-qa.json')),'artifacts/fire-offline-qa.json','Run the exact installed QA smoke suite without connectivity, verify named-plan/persisted preferences across process restart and restore settings and ordinary data')
check('Fire portrait/landscape with system large text',verify_layout(read_json('artifacts/fire-layout-qa.json')),'artifacts/fire-layout-qa.json','Run QA recipe, pantry and named-plan flows in portrait/landscape at real system font scale 2.0; restore settings and preserve ordinary data')
check('Fire local document-provider backup flows',verify_documents(read_json('artifacts/fire-document-qa.json')),'artifacts/fire-document-qa.json','Exercise actual JSON/ZIP picker cancellation, export, nonempty-kitchen rejection and restore round trips on QA; preserve ordinary data and remove only test exports')
check('Physical device QA',False,'docs/DEVICE_QA.md; artifacts/fire-repeat-idle.json; artifacts/fire-navigation-locales.json; artifacts/fire-supplement-20261224.json','Verify other hardware, screen reader, natural idle/quotas/reboot/clock changes, permissions, microphone, speech quality and real-photo OCR')
notices=ROOT/'legal/third-party/manifest.json'
check('Native notice source collection',verify_notices(read_json('artifacts/packaged-notices-verification.json')),'legal/third-party/manifest.json; artifacts/packaged-notices-verification.json','Verify original notice hashes, complete offline text, exact APK asset bytes and current dependency inventory; legal approval remains separate')
inventory=read_json('docs/dependencies/runtime-inventory.json')
check('Resolved dependency inventory',bool(inventory.get('components')) and all(c.get('licenses') for c in inventory['components']),'docs/dependencies/runtime-inventory.json','Generate from exact releaseRuntimeClasspath and resolve missing licence declarations')
check('Licensing/privacy approval',False,'THIRD_PARTY_NOTICES.md; docs/PRIVACY_REVIEW.md','Publisher O. Bankole confirmed; approval of distribution obligations, production service-operation details and privacy disclosures remains pending')
check('Publisher-signed release device test',False,'artifacts/production-candidate.json; artifacts/publisher-signing.json; artifacts/publisher-recovery.json; artifacts/production-device-preflight.json; artifacts/publisher-device-compatibility.json; artifacts/fire-amazon-lat-qa.json','Production candidate signature/configuration checks are separate from hardware approval. Historical Amazon-delivered version 2 smoke/monthly observations do not test this exact production APK. Verify the separately saved PKCS#12 password and recovery on another trusted computer, then test the exact signed production APK on safe hardware.')
check('Final store and website metadata',False,'marketing/amazon-console-draft.json; artifacts/amazon-metadata-sync-20261203.json; artifacts/amazon-production-draft-20261204.json','Twelve descriptions and eight artwork sets are saved. The 4 December production-v4 draft upload was byte-matched after download and remains Not Submitted; version 5 requires its own upload and readback. Review device selection/API-36 exclusions, testing-instruction persistence, native/legal/commercial approval, remaining feature pages and full policy translations beyond English and French, final store URL and approved hardware screenshots before submission')
check('Core product implementation',verify_core_product(),'artifacts/core-product-qa.json; docs/PRODUCT_ACCEPTANCE.md','Verify executed core implementation tests and isolated Fire flows. Full provider/device, language and commercial approvals remain separate release gates.')
result={'generatedAt':datetime.now(timezone.utc).isoformat(),'submission_ready':all(c['status']=='passed' for c in checks),
 'publishing_permitted':False,'git_push_permitted':True,'publication':'Private LAT explicitly authorized and submitted; public store release remains conditional on every readiness gate; website deployment not authorized; source commits and GitHub pushes authorized','checks':checks}
(ROOT/'artifacts/submission-readiness.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({'passed':sum(c['status']=='passed' for c in checks),'pending':sum(c['status']!='passed' for c in checks),'submission_ready':result['submission_ready'],'published':False}))
parser=argparse.ArgumentParser();parser.add_argument('--strict',action='store_true');args=parser.parse_args()
if args.strict and not result['submission_ready']:raise SystemExit(1)
