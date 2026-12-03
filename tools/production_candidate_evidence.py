"""Build-time production APK inspection. Never installs, uploads or approves release."""
import argparse
import json
import os
import re
import struct
import subprocess
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from build_evidence import ROOT, build_log_text, digest, input_hashes, verify as verify_build

OUTPUT = 'build/production-candidate'
REPORT = ROOT / 'artifacts/production-candidate.json'
ENDPOINT = 'https://dishnest-receipt-verifier.lanraybanks.workers.dev/v1/verify'
CONTROLLERS = ['tools/prepare_production_candidate.ps1', 'tools/production_candidate_evidence.py']


def production_profile(deployment, lat):
    if not isinstance(deployment, dict) or not isinstance(lat, dict):
        raise ValueError('Deployment evidence must be an object')
    if (deployment.get('plan') != 'Workers Free' or deployment.get('paid_upgrade') is not False
            or deployment.get('deployment_authorized') is not True
            or deployment.get('free_plan_ui_verified') is not True):
        raise ValueError('Approved Free-plan deployment evidence required')
    profiles = deployment.get('checks', [])
    if not isinstance(profiles, list) or not all(isinstance(p, dict) for p in profiles):
        raise ValueError('Malformed deployment profiles')
    production = [p for p in profiles if p.get('profile') == 'production']
    if len(production) != 1 or production[0].get('endpoint') != ENDPOINT:
        raise ValueError('Exact production endpoint required')
    public = production[0].get('public_key')
    others = [p.get('public_key') for p in profiles if p.get('profile') != 'production']
    others.append(lat.get('public_key'))
    if not public or public in others:
        raise ValueError('Production key must be distinct from test keys')
    return production[0]


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8-sig'))


def check_inputs():
    if not verify_build():
        raise ValueError('Current normal build/test provenance required')
    return production_profile(read('artifacts/billing-deployment.json'), read('artifacts/billing-lat-deployment.json'))


def check_config(config, profile):
    expected = {'DEBUG': 'false', 'APPLICATION_ID': '"com.dishnest.app"', 'BUILD_TYPE': '"release"',
                'BILLING_ENABLED': 'true', 'BILLING_ENVIRONMENT': '"production"',
                'BILLING_VERIFY_URL': json.dumps(profile['endpoint']),
                'BILLING_PUBLIC_KEY': json.dumps(profile['public_key'])}
    for name, value in expected.items():
        if not re.search(r'\b' + name + r'\s*=\s*' + re.escape(value) + r'\s*;', config):
            raise ValueError('Wrong production BuildConfig field: ' + name)


def dex_build_config(data):
    """Read constant BuildConfig values from the actual DEX, not just generated Java."""
    if not data.startswith(b'dex\n') or len(data) < 112:
        raise ValueError('Invalid DEX header')
    def uint(offset):
        return struct.unpack_from('<I', data, offset)[0]
    def uleb(offset):
        value = 0
        for shift in range(0, 35, 7):
            byte = data[offset]
            offset += 1
            value |= (byte & 127) << shift
            if byte < 128:
                return value, offset
        raise ValueError('Invalid DEX integer')
    strings = []
    for i in range(uint(56)):
        start = uint(uint(60) + 4 * i)
        _, start = uleb(start)
        end = data.index(b'\0', start)
        # Only ASCII descriptors, field names and configuration values are used.
        strings.append(data[start:end])
    types = [strings[uint(uint(68) + 4 * i)] for i in range(uint(64))]
    for i in range(uint(96)):
        entry = uint(100) + 32 * i
        if types[uint(entry)] != b'Lcom/dishnest/app/BuildConfig;':
            continue
        offset = uint(entry + 24)
        count, offset = uleb(offset)
        for _ in range(3):
            _, offset = uleb(offset)
        fields, index = [], 0
        for _ in range(count):
            delta, offset = uleb(offset)
            _, offset = uleb(offset)
            index += delta
            field = uint(84) + 8 * index
            fields.append((strings[uint(field + 4)].decode('ascii'), types[struct.unpack_from('<H', data, field + 2)[0]]))
        values_offset = uint(entry + 28)
        value_count, offset = uleb(values_offset) if values_offset else (0, 0)
        if value_count > count:
            raise ValueError('Too many DEX static values')
        values = []
        for _ in range(value_count):
            header = data[offset]
            offset += 1
            kind, argument = header & 31, header >> 5
            if kind == 31:
                if argument > 1:
                    raise ValueError('Invalid DEX boolean')
                value = bool(argument)
            elif kind == 30:
                value = None
            else:
                size = argument + 1
                value = int.from_bytes(data[offset:offset + size], 'little')
                offset += size
                if kind == 23:
                    value = strings[value].decode('ascii')
                elif kind != 4:
                    raise ValueError('Unexpected BuildConfig constant type')
            values.append(value)
        return {name: values[n] if n < len(values) else (False if type_name == b'Z' else None)
                for n, (name, type_name) in enumerate(fields)}
    return None


def check_packaged_config(values, profile):
    expected = {'DEBUG': False, 'APPLICATION_ID': 'com.dishnest.app', 'BUILD_TYPE': 'release',
                'BILLING_ENABLED': True, 'BILLING_ENVIRONMENT': 'production',
                'BILLING_VERIFY_URL': profile['endpoint'], 'BILLING_PUBLIC_KEY': profile['public_key']}
    if not isinstance(values, dict) or any(type(values.get(k)) is not type(v) or values.get(k) != v for k, v in expected.items()):
        raise ValueError('Packaged DEX does not have the approved production billing configuration')


def inspect(unsigned_only=False):
    profile = check_inputs()
    folder = ROOT / OUTPUT
    unsigned = folder / 'app/outputs/apk/release/app-release-unsigned.apk'
    apk = unsigned if unsigned_only else folder / 'DishNest-0.1.0-production.apk'
    config = folder / 'app/generated/source/buildConfig/release/com/dishnest/app/BuildConfig.java'
    check_config(config.read_text(encoding='utf-8'), profile)
    verifier_class = folder / 'app/tmp/kotlin-classes/release/com/dishnest/app/platform/EntitlementVerifier.class'
    contract_paths = ['artifacts/production-billing-lifecycle-contract.json', 'artifacts/production-billing-live-contract.json']
    for path in contract_paths:
        proof = read(path)
        expected_paths = ['tools/verify_billing_contract.mjs', 'billing-server/verification.mjs', verifier_class.relative_to(ROOT).as_posix()]
        if path.endswith('live-contract.json'):
            expected_paths.append('billing-server/worker.mjs')
        if not isinstance(proof, dict) or proof.get('passed') is not True or any(proof.get('sourceSha256', {}).get(p) != digest(ROOT / p) for p in expected_paths):
            raise ValueError('Production compiled-verifier contract evidence is stale or failed')
    lifecycle = read(contract_paths[0])
    if len(lifecycle.get('checks', [])) != 13 or not all(c.get('passed') is True for c in lifecycle['checks']):
        raise ValueError('Production lifecycle fixture matrix incomplete')
    live = read(contract_paths[1])
    if len(live.get('checks', [])) != 1 or live['checks'][0].get('profile') != 'production' or live['checks'][0].get('signed_inactive') is not True or live['checks'][0].get('wrong_account_rejected') is not True:
        raise ValueError('Production live negative-receipt contract missing')
    log = folder / 'build.log'
    if 'BUILD SUCCESSFUL' not in build_log_text(log.read_bytes()):
        raise ValueError('Production build/lint did not pass')
    lint = folder / 'app/reports/lint-results-release.xml'
    issues = ET.parse(lint).getroot().findall('issue')
    if any(i.get('severity') in {'Error', 'Fatal'} for i in issues):
        raise ValueError('Production lint errors')
    sdk = Path(os.environ['LOCALAPPDATA']) / 'Android/Sdk/build-tools/35.0.0'
    certificate = read('artifacts/publisher-signing.json')['certificateSha256']
    if not unsigned_only:
        signature = subprocess.check_output([str(sdk / 'apksigner.bat'), 'verify', '--verbose', '--print-certs', str(apk)], text=True)
        if 'Signer #1 certificate SHA-256 digest: ' + certificate not in signature:
            raise ValueError('Permanent publisher certificate mismatch')
    subprocess.run([str(sdk / 'zipalign.exe'), '-c', '-P', '16', '4', str(apk)], capture_output=True, check=True)
    metadata = subprocess.check_output([str(sdk / 'aapt.exe'), 'dump', 'badging', str(apk)], text=True, encoding='utf-8')
    if "name='com.dishnest.app'" not in metadata or 'application-debuggable' in metadata:
        raise ValueError('Wrong package or debuggable APK')
    version = re.search(r"^package:.*versionCode='(\d+)'.*versionName='([^']+)'", metadata, re.MULTILINE)
    source = (ROOT / 'app/build.gradle.kts').read_text(encoding='utf-8')
    expected_version = re.search(r'versionCode\s*=\s*(\d+)', source)
    expected_name = re.search(r'versionName\s*=\s*"([^"]+)"', source)
    if not version or not expected_version or not expected_name or version.groups() != (expected_version[1], expected_name[1]):
        raise ValueError('Packaged version does not match current release inputs')
    manifest = subprocess.check_output([str(sdk / 'aapt.exe'), 'dump', 'xmltree', str(apk), 'AndroidManifest.xml'], text=True, encoding='utf-8')
    for receiver in ['com.amazon.device.iap.ResponseReceiver', 'com.amazon.device.drm.ResponseReceiver']:
        if receiver not in manifest:
            raise ValueError('Amazon receiver missing: ' + receiver)
    libraries = []
    with ZipFile(apk) as packaged, ZipFile(unsigned) as original:
        if packaged.testzip():
            raise ValueError('APK CRC failure')
        for name in original.namelist():
            if original.read(name) != packaged.read(name):
                raise ValueError('Signing changed APK payload')
        for name in set(packaged.namelist()) - set(original.namelist()):
            if not name.startswith('META-INF/') or name.rsplit('.', 1)[-1] not in {'MF', 'SF', 'RSA', 'DSA', 'EC'}:
                raise ValueError('Unexpected signing payload')
        for asset in ['AppstoreAuthenticationKey.pem', 'third-party-notices.txt']:
            if packaged.read('assets/' + asset) != (ROOT / 'app/src/main/assets' / asset).read_bytes():
                raise ValueError('Production asset differs: ' + asset)
        dex_files = [packaged.read(n) for n in packaged.namelist() if re.fullmatch(r'classes\d*\.dex', n)]
        configs = [packaged_values for data in dex_files if (packaged_values := dex_build_config(data)) is not None]
        if len(configs) != 1:
            raise ValueError('Exactly one packaged BuildConfig required')
        check_packaged_config(configs[0], profile)
        dex = b''.join(dex_files)
        for value in [profile['endpoint'], profile['public_key']]:
            if value.encode() not in dex:
                raise ValueError('Production binding missing from packaged DEX')
        for forbidden in ['PurchaseStatusActivity', 'FixtureBootstrap', 'dishnest-receipt-verifier-lat.lanraybanks.workers.dev', 'dishnest-receipt-verifier-sandbox.lanraybanks.workers.dev']:
            if forbidden.encode() in dex:
                raise ValueError('Test configuration or fixture leaked into production DEX')
        for name in packaged.namelist():
            if not name.startswith('lib/') or not name.endswith('.so'):
                continue
            data = packaged.read(name)
            if data[:4] != b'\x7fELF':
                raise ValueError('Invalid native library')
            is64 = data[4] == 2
            endian = '<' if data[5] == 1 else '>'
            offset = struct.unpack_from(endian + ('Q' if is64 else 'I'), data, 32 if is64 else 28)[0]
            size, count = struct.unpack_from(endian + 'HH', data, 54 if is64 else 42)
            loads = [struct.unpack_from(endian + ('Q' if is64 else 'I'), data, offset + i * size + (48 if is64 else 28))[0]
                     for i in range(count) if struct.unpack_from(endian + 'I', data, offset + i * size)[0] == 1]
            if not loads or (is64 and min(loads) < 16384):
                raise ValueError('Native LOAD alignment failed')
            libraries.append(name)
    if not libraries:
        raise ValueError('Expected native libraries missing')
    paths = [apk, unsigned, config, log, lint, verifier_class] + [ROOT / p for p in CONTROLLERS]
    paths += [ROOT / p for p in ['artifacts/billing-deployment.json', 'artifacts/billing-lat-deployment.json', 'artifacts/publisher-signing.json']]
    paths += [ROOT / p for p in contract_paths]
    return dict(apk=apk.relative_to(ROOT).as_posix(), apkSha256=digest(apk), certificateSha256=None if unsigned_only else certificate,
                expectedCertificateSha256=certificate, signed=not unsigned_only,
                sourceSha256=input_hashes(), evidenceSha256={p.relative_to(ROOT).as_posix(): digest(p) for p in paths},
                environment='production', billingEnabled=True, endpoint=profile['endpoint'], publicKey=profile['public_key'],
                  package='com.dishnest.app', versionCode=int(version[1]), versionName=version[2],
                  debuggable=False, signatureVerified=not unsigned_only, payloadUnchanged=True,
                zipAlignment16k=True, nativeLoadAlignment16k=True, nativeLibraries=len(libraries),
                packagedAssetsVerified=True, amazonReceiversPresent=True, testBindingsAbsent=True,
                packagedBillingConstantsVerified=True,
                productionReceiptVerifierContractTested=True,
                lintErrors=0, lintWarnings=sum(i.get('severity') == 'Warning' for i in issues), normalBuildUnchanged=True,
                deviceInstalled=False, deviceDataModified=False, uploaded=False, submitted=False,
                serviceDeployedByThisBuild=False, paidServicesEnabled=False, productionReady=False,
                remaining=(['Sign with the existing permanent publisher key'] if unsigned_only else []) + ['Actual Amazon purchase lifecycle and production-profile validation',
                           'Exact production APK hardware QA', 'Portable publisher signing-key recovery',
                           'Remaining language, privacy/licensing, metadata and scope release gates'])


def verify():
    try:
        report = json.loads(REPORT.read_text(encoding='utf-8'))
        report.pop('generatedAt')
        return report == inspect(unsigned_only=report.get('signed') is False)
    except (OSError, ValueError, KeyError, TypeError, IndexError, struct.error, BadZipFile, subprocess.CalledProcessError):
        return False


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check-inputs', action='store_true')
    parser.add_argument('--record', action='store_true')
    parser.add_argument('--unsigned', action='store_true')
    args = parser.parse_args()
    if args.check_inputs:
        check_inputs()
        print('Approved production configuration and normal build evidence verified.')
    elif args.record:
        report = inspect(unsigned_only=args.unsigned)
        report['generatedAt'] = datetime.now(timezone.utc).isoformat()
        REPORT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({k: report[k] for k in ['apk', 'apkSha256', 'billingEnabled', 'environment', 'signatureVerified', 'lintErrors', 'productionReady']}))
    else:
        passed = verify()
        print(json.dumps({'currentProductionCandidateEvidence': passed, 'releaseApproved': False}))
        raise SystemExit(0 if passed else 1)
