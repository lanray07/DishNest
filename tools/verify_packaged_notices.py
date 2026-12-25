"""Audit offline notices and the production release classpath without modifying an APK."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'artifacts/packaged-notices-verification.json'
RESOLVED = ROOT / 'build/production-candidate/runtime-components.json'
INIT = ROOT / 'tools/dependency-inventory.init.gradle'
PRODUCTION = 'build/production-candidate/DishNest-0.1.0-production.apk'
PUBLISHER = 'app/build/outputs/apk/release/app-release-publisher.apk'
APKS = (
    'app/build/outputs/apk/debug/app-debug.apk',
    'app/build/outputs/apk/qa/app-qa.apk',
    'app/build/outputs/apk/release/app-release-unsigned.apk',
    PUBLISHER, PRODUCTION,
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def resolve():
    profile = next(p for p in read(ROOT / 'artifacts/billing-deployment.json')['checks']
                   if p['profile'] == 'production')
    subprocess.run([
        'gradlew.bat', '--offline', '--no-daemon', '--max-workers=2', '--console=plain',
        '-I', str(INIT.relative_to(ROOT)), ':app:writeRuntimeInventory',
        '-Pdishnest.productionInventory=true', '-Pdishnest.billing.enabled=true',
        '-Pdishnest.billing.environment=production', '-Pdishnest.billing.url=' + profile['endpoint'],
        '-Pdishnest.billing.publicKey=' + profile['public_key'],
    ], cwd=ROOT, check=True, timeout=360)


def check_components(resolved, reviewed):
    fields = ('group', 'name', 'version', 'file', 'sha256')

    def keys(rows):
        return [tuple(row[field] for field in fields) for row in rows]

    actual = keys(resolved)
    # Gradle can repeat the same artifact across variants. Preserve multiplicity on both sides.
    if not actual or sorted(actual) != sorted(keys(reviewed)):
        raise ValueError('Production runtime artifacts differ from the licence inventory')
    for item in reviewed:
        if not item.get('licenses') or not all(lic.get('name') and lic.get('url') for lic in item['licenses']):
            raise ValueError('Dependency licence metadata missing')
    return len(set(actual))


def check_apk(path, notice):
    with ZipFile(path) as apk:
        name = 'assets/third-party-notices.txt'
        if apk.namelist().count(name) != 1 or apk.read(name) != notice:
            raise ValueError('Missing, changed or duplicate notice in ' + path.name)
    return digest(path.read_bytes())


def inspect():
    manifest_path = ROOT / 'legal/third-party/manifest.json'
    manifest = read(manifest_path)
    notice = (ROOT / 'app/src/main/assets/third-party-notices.txt').read_bytes()
    text = notice.decode('utf-8').replace('\r\n', '\n')
    checked = []
    for item in manifest['files']:
        source = manifest_path.parent / item['file']
        if source.parent != manifest_path.parent or source.name in checked:
            raise ValueError('Unexpected notice source')
        raw = source.read_bytes()
        if not raw or digest(raw) != item['sha256']:
            raise ValueError('Notice source hash mismatch')
        if raw.decode('utf-8').replace('\r\n', '\n') not in text or item['url'] not in text:
            raise ValueError('Missing original notice or source URL')
        checked.append(source.name)
    if not checked:
        raise ValueError('Empty notice manifest')
    candidate = read(ROOT / 'artifacts/production-candidate.json')
    publisher = read(ROOT / 'artifacts/publisher-signing.json')
    binaries = {name: check_apk(ROOT / name, notice) for name in APKS}
    if (candidate['apk'] != PRODUCTION or candidate['signed'] is not True or
            candidate['signatureVerified'] is not True or candidate['apkSha256'] != binaries[PRODUCTION] or
            publisher['signedApk'] != PUBLISHER or publisher['signedSha256'] != binaries[PUBLISHER]):
        raise ValueError('Signed package mismatch')
    inventory_path = ROOT / 'docs/dependencies/runtime-inventory.json'
    components = read(inventory_path)['components']
    distinct = check_components(read(RESOLVED), components)
    cache = Path(os.environ.get('GRADLE_USER_HOME', str(Path.home() / '.gradle'))) / 'caches/modules-2/files-2.1'
    for component in components:
        directory = cache / component['group'] / component['name'] / component['version']
        matches = directory.glob('*/' + component['file'])
        if not any(digest(p.read_bytes()) == component['sha256'] for p in matches):
            raise ValueError('Resolved dependency artifact missing or changed: ' + component['name'])
    return dict(passed=True, scope='Original notices, exact APK asset bytes and production runtime inventory',
                originalNoticeCount=len(checked), originalNoticeFiles=checked, apkSha256=binaries,
                noticeAssetSha256=digest(notice), manifestSha256=digest(manifest_path.read_bytes()),
                resolvedDependencyCount=len(components), distinctArtifacts=distinct, resolvedDependencyHashesVerified=True,
                dependencyInventorySha256=digest(inventory_path.read_bytes()),
                productionRuntimeSha256=digest(RESOLVED.read_bytes()), inventoryTaskSha256=digest(INIT.read_bytes()),
                controllerSha256=digest(Path(__file__).read_bytes()), publisherLegalApproval=False,
                proprietaryAmazonTermsApproval=False, sourceOrAppDataModified=False)


def verify(report):
    try:
        return (isinstance(report, dict) and report.get('passed') is True and
                report.get('publisherLegalApproval') is False and report.get('proprietaryAmazonTermsApproval') is False
                and report == inspect())
    except (BadZipFile, OSError, KeyError, ValueError, TypeError, AttributeError):
        return False


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--resolve', action='store_true', help='Resolve production dependencies offline before checking')
    if parser.parse_args().resolve:
        resolve()
    result = inspect()
    REPORT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'originalNotices': result['originalNoticeCount'], 'apks': len(result['apkSha256']),
                      'productionArtifacts': result['resolvedDependencyCount'], 'legalApproval': False}))
