"""Check navigation exposed to accessibility services on the isolated API 28 Fire app."""
import base64
import ctypes
from datetime import datetime, timezone
from pathlib import Path
import json
import re
import subprocess
import time
import uuid
import xml.etree.ElementTree as ET

from build_evidence import ROOT, digest, verify
from fire_data_guard import persistent_paths
from run_fire_offline_checks import ADB, QA

TAGS = 'en-GB en-US es fr de it pt-BR pt-PT nl pl ar hi ja ko zh-Hans zh-Hant tr id sv'.split()
PREF = 'shared_prefs/app_language.xml'
KEYS = ['nav_home', 'nav_recipes', 'nav_plan', 'nav_shop', 'nav_pantry', 'nav_settings']


def qualifier(tag):
    if tag.startswith('zh-'):
        return 'b+' + tag.replace('-', '+')
    return 'in' if tag == 'id' else tag.replace('-', '-r')


def labels(tag):
    path = ROOT / 'app/src/main/res' / ('values-' + qualifier(tag)) / 'strings.xml'
    return {n.attrib['name']: n.text.replace("\\'", "'") for n in ET.parse(path).findall('string')
            if n.attrib['name'] in KEYS}


def require(value, message):
    if not value:
        raise RuntimeError(message)


def probe():
    require(verify() and QA == 'com.dishnest.app.qa', 'Current build and isolated QA required')
    devices = [line.split()[0] for line in subprocess.check_output([str(ADB), 'devices']).decode().splitlines()
               if re.fullmatch(r'\S+\s+device\s*', line)]
    require(len(devices) == 1, 'One authorized Fire required')

    def adb(*args, data=None):
        result = subprocess.run([str(ADB), '-s', devices[0], *args], input=data, capture_output=True, timeout=55)
        require(result.returncode == 0, 'ADB operation failed')
        return result.stdout.decode().strip()

    def ordinary():
        prefix = ('shell', 'run-as', 'com.dishnest.app')
        paths = persistent_paths(adb(*prefix, 'pwd'), adb(*prefix, 'find', '.', '-type', 'f'))
        hashes = {}
        for name in paths:
            require(re.fullmatch(r'\./[\w./-]+', name), 'Unexpected file path')
            value = adb(*prefix, 'sha256sum', name).split()[0]
            require(re.fullmatch('[0-9a-f]{64}', value), 'Incomplete owner comparison')
            hashes[name] = value
        return hashes

    def unlocked():
        policy = adb('shell', 'dumpsys', 'window', 'policy')
        require('isStatusBarKeyguard=false' in policy and adb('shell', 'am', 'get-current-user') == '0',
                'Unlocked owner profile required')

    def no_pref():
        files = adb('shell', 'run-as', QA, 'ls', 'shared_prefs').splitlines()
        return not any(f.startswith('app_language') for f in files)

    unlocked()
    require(adb('shell', 'getprop', 'ro.build.version.sdk') == '28' and
            adb('shell', 'getprop', 'ro.product.model') == 'KFTRWI', 'Expected API 28 Fire')
    expected = digest(ROOT / 'app/build/outputs/apk/qa/app-qa.apk')
    path = adb('shell', 'pm', 'path', QA).removeprefix('package:')
    require(re.fullmatch(r'/data/app/[\w.=+/-]+/base.apk', path) and
            adb('shell', 'sha256sum', path).split()[0] == expected, 'QA APK mismatch')
    before = ordinary()
    require(no_pref(), 'Existing QA language preference must be preserved')
    report = dict(testedAt=datetime.now(timezone.utc).isoformat(), package=QA, model='KFTRWI', api=28,
                  apkSha256=expected, controllerSha256=digest(Path(__file__)), locales={},
                  method='Cold launch with QA-only locale preference. Read visible UI Automator navigation labels.',
                  screenReaderTested=False, pickerTested=False, nativeReview=False, passed=False)
    try:
        for tag in TAGS:
            unlocked()
            adb('shell', 'am', 'force-stop', QA)
            xml = f'<map><string name="tag">{tag}</string></map>'
            adb('shell', '-T', 'run-as', QA, 'sh', '-c', f"'base64 -d > {PREF}'", data=base64.b64encode(xml.encode()))
            adb('shell', 'am', 'start', '-W', '-n', QA + '/com.dishnest.app.MainActivity')
            expected_labels = labels(tag)
            require(len(expected_labels) == len(KEYS), 'Missing resources')
            missing = None
            for _ in range(5):
                unlocked()
                temp = '/data/local/tmp/dishnest-navigation-' + uuid.uuid4().hex + '.xml'
                try:
                    result = adb('shell', 'uiautomator', 'dump', temp)
                    if temp not in result:
                        time.sleep(0.5)
                        continue
                    tree = ET.fromstring(adb('exec-out', 'cat', temp))
                finally:
                    adb('shell', 'rm', '-f', temp)
                seen = {v for n in tree.iter('node') if n.get('package') == QA and n.get('enabled') == 'true'
                        for v in (n.get('text'), n.get('content-desc'))}
                missing = [key for key in KEYS if expected_labels[key] not in seen]
                if not missing:
                    break
            require(missing is not None, 'No accessible tree')
            report['locales'][tag] = dict(missing=missing, matched=len(KEYS) - len(missing))
            print(tag, missing, flush=True)
    finally:
        adb('shell', 'am', 'force-stop', QA)
        adb('shell', 'run-as', QA, 'rm', '-f', PREF)
        report['qaPreferenceRestored'] = no_pref()
        report['ownerFilesUnchanged'] = before == ordinary()
        report['passed'] = (report['ownerFilesUnchanged'] and report['qaPreferenceRestored']
                            and len(report['locales']) == len(TAGS)
                            and all(not item['missing'] for item in report['locales'].values()))
        (ROOT / 'artifacts/fire-navigation-locales.json').write_text(json.dumps(report, indent=2) + '\n')
    require(report['passed'], 'Navigation evidence incomplete')


if __name__ == '__main__':
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    kernel.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel.CreateMutexW(None, True, 'Local\\DishNestFireQa')
    require(handle and ctypes.get_last_error() != 183, 'Another QA controller is running')
    try:
        probe()
    finally:
        kernel.CloseHandle(handle)
