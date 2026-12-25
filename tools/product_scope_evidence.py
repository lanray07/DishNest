"""Verify core implementation evidence separately from release/integration approval."""
import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from build_evidence import verify as verify_build, digest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'artifacts/core-product-qa.json'
SUITES = {'DemoEligibilityTest':1, 'ReadinessDataTest':8, 'FeatureScopeTest':6, 'RecipeQueryTest':2, 'VoiceLocalesTest':3,
          'PriorityLocaleTest':4, 'ThemeUiTest':3, 'VoiceFallbackUiTest':2, 'AppLanguagesTest':3}

def passed_suite(root):
    cases = root.findall('testcase')
    return bool(cases) and int(root.get('tests', 0)) == len(cases) and all(
        int(root.get(key, 0)) == 0 for key in ('failures', 'errors', 'skipped')) and not any(
            case.find(tag) is not None for case in cases for tag in ('failure', 'error', 'skipped'))

def current():
    if not verify_build():
        raise ValueError('Current complete Android verification required')
    paths = [ROOT/'artifacts/build-provenance.json', ROOT/'docs/PRODUCT_ACCEPTANCE.md',
             ROOT/'tools/product_scope_evidence.py', ROOT/'tools/fire_data_guard.py',
             ROOT/'tools/run_fire_native_checks.py']
    suites = {}
    for name in SUITES:
        path = ROOT/f'app/build/test-results/testDebugUnitTest/TEST-com.dishnest.app.{name}.xml'
        root = ET.parse(path).getroot()
        if root.get('name') != 'com.dishnest.app.' + name or not passed_suite(root) or int(root.get('tests', 0)) < SUITES[name]:
            raise ValueError('Required executed implementation cases missing: ' + name)
        suites[name] = [case.get('name') for case in root.findall('testcase')]
        paths.append(path)
    locale_path = ROOT/'localisation/validation.json'
    locales = json.loads(locale_path.read_text(encoding='utf-8'))
    if (locales.get('resource_complete') is not True or len(locales.get('locales', [])) != 19
            or locales.get('unimplemented_priority_locales') != [] or not locales.get('source_sha256')):
        raise ValueError('All priority resource bundles required')
    resource_inputs = list((ROOT/'app/src/main/res').glob('values*/strings.xml')) + [
        ROOT/'app/src/main/res/xml/app_locales.xml', ROOT/'app/src/main/java/com/dishnest/app/platform/AppLanguages.kt',
        ROOT/'tools/localize.py', ROOT/'localisation/authored/billing-terms.json']
    if set(locales['source_sha256']) != {p.relative_to(ROOT).as_posix() for p in resource_inputs}:
        raise ValueError('Incomplete localization source binding')
    if any(row.get('status') != 'resource-complete' for row in locales['locales']):
        raise ValueError('An app locale is incomplete')
    for name, expected in locales['source_sha256'].items():
        if digest(ROOT/name) != expected:
            raise ValueError('Stale localization resource report')
    paths.append(locale_path)
    apks = [(ROOT/'app/build/outputs/apk/qa/app-qa.apk', 'apkSha256'),
            (ROOT/'app/build/outputs/apk/androidTest/qa/app-qa-androidTest.apk', 'instrumentationApkSha256')]
    for file, minimum in [('fire-native-qa.json', 6), ('fire-device-qa.json', 15)]:
        path = ROOT/'artifacts'/file
        report = json.loads(path.read_text(encoding='utf-8-sig'))
        if (report.get('passed') is not True or report.get('passedTests', 0) < minimum or
                any(report.get(key) != digest(apk) for apk, key in apks)):
            raise ValueError('Current isolated Fire core cases required')
        if file == 'fire-native-qa.json' and (report.get('ordinaryDataHashesUnchanged') is not True or
                report.get('dataGuardSha256') != digest(ROOT/'tools/fire_data_guard.py') or
                report.get('controllerSha256') != digest(ROOT/'tools/run_fire_native_checks.py')):
            raise ValueError('Verified ordinary-data guard required')
        paths.append(path)
    return dict(coreImplementationVerified=True, executedHostCases=suites,
        appLocaleVariants=19, sourceSha256={p.relative_to(ROOT).as_posix():digest(p) for p in paths},
        evidenceScope='Core implementation and isolated Fire flows; not complete hardware, native-language or commercial acceptance',
        releaseApproved=False, actualProductionPurchasesApproved=False, publicSubmissionPerformed=False,
        remaining=['Native-language review', 'Actual speech providers/OCR/accessibility and full device matrix',
                   'Amazon annual expiry/lifetime and production purchase lifecycle', 'Exact production-signed hardware testing',
                   'Publisher key recovery and legal/privacy/licensing approval', 'Final store/website localization and upload approval'])

def verify(report=None):
    try:
        if report is None:
            report = json.loads(REPORT.read_text(encoding='utf-8'))
        return report == current()
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError):
        return False

if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--record',action='store_true');args=parser.parse_args()
    if args.record:
        REPORT.write_text(json.dumps(current(),indent=2)+'\n',encoding='utf-8')
    passed=verify()
    print(json.dumps({'currentCoreImplementationEvidence':passed,'releaseApproved':False}))
    raise SystemExit(0 if passed else 1)
