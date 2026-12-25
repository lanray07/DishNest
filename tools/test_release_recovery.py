import copy
import json
import unittest
from build_evidence import ROOT, digest
from recovery_evidence import verified_local_copy
from fire_doze_evidence import verify_repeat


class ReleaseRecoveryTest(unittest.TestCase):
    def test_recovered_apk_matches_current_candidate(self):
        candidate = json.loads((ROOT / 'artifacts/production-candidate.json').read_text())
        trial = json.loads((ROOT / 'artifacts/recovered-signing-test.json').read_text())
        unsigned = 'build/production-candidate/app/outputs/apk/release/app-release-unsigned.apk'
        self.assertEqual(trial['controllerSha256'], digest(ROOT / 'tools/test_recovered_signing.ps1'))
        self.assertEqual(trial['unsignedApkSha256'], digest(ROOT / unsigned))
        self.assertEqual(trial['certificateSha256'], candidate['certificateSha256'])
        self.assertEqual(trial['versionCode'], candidate['versionCode'])
        self.assertEqual(trial['recoveredApkSha256'], candidate['apkSha256'])
        self.assertEqual(trial['recoveredApkSha256'], digest(ROOT / candidate['apk']))
        for key in ('recoveredSignerVerified', 'byteIdenticalToProduction', 'temporaryCopyRemoved'):
            self.assertIs(trial[key], True)
        self.assertIs(trial['independentMachine'], False)
        self.assertIs(trial['uploaded'], False)

    def test_local_backup_only(self):
        record = json.loads((ROOT / 'artifacts/publisher-recovery.json').read_text())
        self.assertTrue(verified_local_copy(record))
        for field in ('independentPasswordConfirmed', 'releaseApproval', 'otherMachineRecoveryVerified',
                      'separateLocalDisk', 'protectedAccess', 'javaPrivateKeyChallenge',
                      'windowsEphemeralPrivateKeyChallenge', 'rejectedIncorrectPassword',
                      'format', 'certificateSha256', 'controllerSha256', 'helperSha256'):
            with self.subTest(field=field):
                self.assertFalse(verified_local_copy({**record, field: not record[field]}))

    def test_separate_idle_observations(self):
        record = json.loads((ROOT / 'artifacts/fire-repeat-idle.json').read_text())
        self.assertTrue(verify_repeat(record))
        for field in ('naturalIdle', 'continuousIdle', 'alarmQuotaReset', 'exactDeliveryTimeMeasured'):
            self.assertFalse(verify_repeat({**record, field: True}))
        first, second = record['windows']
        for windows in ([first], [second, first], [first, first]):
            self.assertFalse(verify_repeat({**record, 'windows': windows}))
        for field, value in [('lastObservedPendingSeconds', float('nan')),
                             ('lastObservedPendingSeconds', second['observationSeconds']),
                             ('forcedIdleRestored', False), ('ordinaryDataHashesUnchanged', False)]:
            broken = copy.deepcopy(record)
            broken['windows'][1][field] = value
            self.assertFalse(verify_repeat(broken))
