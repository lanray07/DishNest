"""Read-only signature/profile preflight. Never installs, clears or uninstalls apps."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from build_evidence import digest
from production_candidate_evidence import verify as verify_candidate

ROOT = Path(__file__).resolve().parents[1]
SDK = Path(os.environ['LOCALAPPDATA']) / 'Android/Sdk'

def main():
    if not verify_candidate():
        raise ValueError('Current signed production candidate evidence required')
    adb = SDK / 'platform-tools/adb.exe'
    devices = [line.split()[0] for line in subprocess.check_output([str(adb), 'devices'], text=True).splitlines()
               if re.fullmatch(r'\S+\s+device', line)]
    if len(devices) != 1:
        raise ValueError('Exactly one authorized device required')
    def read(*args):
        result = subprocess.run([str(adb), '-s', devices[0], *args], capture_output=True, timeout=60)
        if result.returncode:
            raise ValueError('Read-only device query failed; private output omitted')
        return result.stdout
    installed = read('shell', 'pm', 'path', 'com.dishnest.app').decode().strip().splitlines()
    if len(installed) != 1 or not installed[0].startswith('package:/data/app/'):
        raise ValueError('Expected single installed APK')
    apk = read('exec-out', 'cat', installed[0].removeprefix('package:'))
    env = os.environ.copy()
    env['JAVA_HOME'] = 'C:/Program Files/Microsoft/jdk-17.0.20.101-hotspot'
    with tempfile.TemporaryDirectory(prefix='dishnest-apk-inspection-') as folder:
        file = Path(folder) / 'installed.apk'; file.write_bytes(apk)
        signature = subprocess.check_output([str(SDK/'build-tools/35.0.0/apksigner.bat'), 'verify', '--print-certs', str(file)], text=True, env=env)
    match = re.search(r'Signer #1 certificate SHA-256 digest: ([0-9a-f]+)', signature)
    if not match:
        raise ValueError('Installed certificate unavailable')
    profiles = []
    for profile in re.findall(r'UserInfo\{(\d+):', read('shell', 'pm', 'list', 'users').decode()):
        packages = read('shell', 'pm', 'list', 'packages', '--user', profile, 'com.dishnest.app').decode().splitlines()
        if 'package:com.dishnest.app' in packages:
            result = subprocess.run([str(adb), '-s', devices[0], 'shell', 'run-as', 'com.dishnest.app', '--user', profile, 'pwd'], capture_output=True, timeout=30)
            profiles.append({'profileId':int(profile), 'privateStorageReadable':result.returncode == 0,
                             'backupVerifiedThisSession':False})
    candidate = json.loads((ROOT/'artifacts/production-candidate.json').read_text())
    matches = match[1] == candidate['certificateSha256']
    report = dict(checkedAt=datetime.now(timezone.utc).isoformat(), controllerSha256=digest(Path(__file__)),
        candidateApkSha256=candidate['apkSha256'], candidateVersionCode=candidate['versionCode'],
        installedApkSha256=hashlib.sha256(apk).hexdigest(), installedCertificateSha256=match[1],
        candidateCertificateSha256=candidate['certificateSha256'], signingCertificatesMatch=matches,
        installedProfiles=profiles, safeInPlaceUpdate=matches, replacementAuthorized=False,
        deviceModified=False, ordinaryDataModified=False, serialIdentifierStored=False,
        productionInstalled=False, productionHardwarePassed=False, publicSubmissionPerformed=False,
        remaining='Different signing identity requires removal from every installed profile. No verified recovery path for all affected profiles; keep ordinary installations intact.' if not matches else 'Signature compatibility alone does not establish hardware or backup approval.')
    (ROOT/'artifacts/production-device-preflight.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'profiles':len(profiles),'safeInPlaceUpdate':matches,'deviceModified':False,'productionHardwarePassed':False}))

if __name__ == '__main__':
    main()
