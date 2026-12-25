"""Inspect the signed billing APK's merged manifest and resolved backup resource offline."""
import json
import os
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree as ET

from build_evidence import ROOT, digest

REPORT = ROOT / 'artifacts/production-privacy.json'
APP = 'com.dishnest.app'
PRIVATE = APP + '.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION'
PERMISSIONS = {PRIVATE} | {'android.permission.' + name for name in (
    'INTERNET', 'RECORD_AUDIO', 'POST_NOTIFICATIONS', 'RECEIVE_BOOT_COMPLETED')}
PUBLIC = {
    ('activity', APP + '.MainActivity'): None,
    ('receiver', APP + '.platform.BootReceiver'): None,
    ('receiver', 'com.amazon.device.iap.ResponseReceiver'): 'com.amazon.inapp.purchasing.Permission.NOTIFY',
    ('receiver', 'com.amazon.device.drm.ResponseReceiver'): 'com.amazon.drm.Permission.NOTIFY',
    ('receiver', 'androidx.profileinstaller.ProfileInstallReceiver'): 'android.permission.DUMP',
}
DOMAINS = {'root', 'file', 'sharedpref', 'database', 'external'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def tree(dump):
    """Parse aapt's indented binary XML dump, keeping attributes on their owning element."""
    stack = [(-1, ET.Element('document'))]
    for line in dump.splitlines():
        text = line.lstrip()
        indent = len(line) - len(text)
        if text.startswith('E: '):
            while stack[-1][0] >= indent:
                stack.pop()
            stack.append((indent, ET.SubElement(stack[-1][1], text.split()[1])))
        elif text.startswith('A: '):
            key, sep, value = text[3:].partition('=')
            key = key.split('(')[0]
            node = stack[-1][1]
            require(sep and key not in node.attrib and indent > stack[-1][0], 'Invalid compiled XML attribute')
            if value.startswith('"'):
                value = value.split('"')[1]
            elif value.startswith('(type '):
                value = str(int(value.split(')')[1], 16))
            node.set(key, value)
    require(len(stack[0][1]) == 1, 'Expected one compiled XML root')
    return stack[0][1][0]


def check_manifest(root):
    require(root.tag == 'manifest' and root.get('package') == APP, 'Unexpected package')
    requested = [n.get('android:name') for n in root if n.tag.startswith('uses-permission')]
    require(set(requested) == PERMISSIONS and len(requested) == len(PERMISSIONS), 'Review permission changes')
    declared = root.findall('permission')
    require(len(declared) == 1 and declared[0].get('android:name') == PRIVATE and
            declared[0].get('android:protectionLevel') == '2', 'Expected signature-only dynamic receiver permission')
    require(len(root.findall('application')) == 1 and not root.findall('instrumentation'), 'Unexpected build')
    app = root.find('application')
    for key in ('allowBackup', 'fullBackupContent', 'usesCleartextTraffic'):
        require(app.get('android:' + key) == '0', 'Unexpected ' + key)
    for key in ('debuggable', 'testOnly'):
        require(app.get('android:' + key, '0') == '0', 'Unexpected ' + key)
    require('android:networkSecurityConfig' not in app.attrib and 'android:backupAgent' not in app.attrib,
            'Review network or backup override')
    found = {}
    for item in app:
        if item.tag not in ('activity', 'activity-alias', 'receiver', 'provider', 'service'):
            continue
        flag = item.get('android:exported')
        require(flag in ('0', '4294967295'), 'Explicit component export flag required')
        if flag != '0':
            key = (item.tag, item.get('android:name'))
            require(key not in found, 'Duplicate exported component')
            found[key] = item.get('android:permission')
    require(found == PUBLIC, 'Review exported components and permissions')
    ref = app.get('android:dataExtractionRules', '')
    require(re.fullmatch(r'@0x[0-9a-f]+', ref), 'Missing data extraction reference')
    return ref[1:]


def check_rules(root):
    require(root.tag == 'data-extraction-rules' and sorted(n.tag for n in root) ==
            ['cloud-backup', 'device-transfer'], 'Unexpected backup sections')
    require(root.find('cloud-backup').get('disableIfNoEncryptionCapabilities') == '4294967295',
            'Missing encryption requirement')
    for section in root:
        require(len(section) == len(DOMAINS) and {n.get('domain') for n in section} == DOMAINS and
                all(n.tag == 'exclude' and n.get('path') == '.' for n in section), 'Incomplete exclusions')


def compiled_xml():
    candidate = json.loads((ROOT / 'artifacts/production-candidate.json').read_text())
    apk = ROOT / candidate['apk']
    require(candidate['signed'] is True and candidate['signatureVerified'] is True and
            candidate['apkSha256'] == digest(apk), 'Signed candidate required')
    sdk = Path(os.environ['LOCALAPPDATA']) / 'Android/Sdk/build-tools/35.0.0'

    def dump(kind, *extra):
        return subprocess.check_output([sdk / 'aapt.exe', 'dump', kind, apk, *extra],
                                       encoding='utf-8', timeout=90)

    manifest = tree(dump('xmltree', 'AndroidManifest.xml'))
    ref = check_manifest(manifest)
    resources = subprocess.check_output([sdk / 'aapt.exe', 'dump', '--values', 'resources', apk],
                                        encoding='utf-8', timeout=90)
    paths = re.findall(r'^\s*resource ' + re.escape(ref) + r' [^\n]+\n\s*\(string\d+\) "(res/[^"]+\.xml)"',
                       resources, re.MULTILINE)
    require(len(paths) == 1, 'Ambiguous compiled backup resource')
    return candidate, manifest, tree(dump('xmltree', paths[0]))


def inspect():
    candidate, _, rules = compiled_xml()
    check_rules(rules)
    return dict(apkSha256=candidate['apkSha256'], versionCode=candidate['versionCode'],
                controllerSha256=digest(Path(__file__)), permissions=sorted(PERMISSIONS),
                exported=[dict(kind=k, name=n, permission=p) for (k, n), p in PUBLIC.items()],
                backupExcludedDomains=sorted(DOMAINS), cloudAndTransferExclusionsVerified=True,
                backupEnabled=False, cleartextEnabled=False, debugEnabled=False, passed=True,
                vendorRetentionVerified=False, legalApproval=False, runtimeTrafficInspected=False)


def verify():
    try:
        return json.loads(REPORT.read_text()) == inspect()
    except (IndexError, TypeError, KeyError, ValueError, OSError, subprocess.SubprocessError):
        return False


if __name__ == '__main__':
    result = inspect()
    REPORT.write_text(json.dumps(result, indent=2) + '\n')
    print('Signed APK manifest and backup exclusions verified.')
