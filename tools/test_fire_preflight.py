from subprocess import CompletedProcess
import unittest

from check_production_device_compatibility import (
    installed_in_profile, profile_ids, storage_readable, update_safe,
)


class FirePreflightTests(unittest.TestCase):
    def test_profile_inventory_requires_complete_owner_and_secondary_rows(self):
        valid = 'Users:\n    UserInfo{0:Owner:13} running\n    UserInfo{10:Secondary:10}'
        self.assertEqual(profile_ids(valid), ['0', '10'])
        for bad in ['', 'Users:', 'Users:\nUserInfo{10:Test:10}', valid + '\nError', valid + '\nUserInfo{0:Owner:13}']:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                profile_ids(bad)

    def test_missing_or_failed_query_cannot_mean_not_installed(self):
        for bad in ['', 'Error: permission denied', 'package:android\nError', 'package:com.dishnest.app']:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                installed_in_profile(bad)
        self.assertFalse(installed_in_profile('package:android\npackage:com.dishnest.app.qa'))
        self.assertTrue(installed_in_profile('package:android\npackage:com.dishnest.app'))

    def test_wrong_profile_alias_and_remote_errors_are_rejected(self):
        def result(path, status=0, error=b''):
            return CompletedProcess([], status, path.encode(), error)
        owner = '/data/data/com.dishnest.app'
        second = '/data/user/10/com.dishnest.app'
        self.assertTrue(storage_readable('0', result(owner)))
        self.assertTrue(storage_readable('10', result(second + '\r\n')))
        for bad in [result(owner), result('run-as: inaccessible'), result(second, 1),
                    result(second, error=b'error'), result(second + '.qa')]:
            self.assertFalse(storage_readable('10', bad))

    def test_matching_signer_does_not_override_missing_profile_recovery(self):
        verified = dict(privateStorageReadable=True, backupVerifiedThisSession=True)
        missing = dict(privateStorageReadable=True, backupVerifiedThisSession=False)
        self.assertFalse(update_safe(True, []))
        self.assertFalse(update_safe(True, [verified, missing]))
        self.assertFalse(update_safe(False, [verified]))
