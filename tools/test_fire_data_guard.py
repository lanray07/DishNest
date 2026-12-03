import unittest
from fire_data_guard import persistent_paths

class OrdinaryDataGuardTest(unittest.TestCase):
    def test_remote_error_cannot_look_like_empty_unchanged_data(self):
        for root, listing in [('run-as: package has corrupt installation: com.dishnest.app', ''),
                              ('/data/data/com.dishnest.app', 'run-as: permission denied'),
                              ('/data/user/10/com.dishnest.app', './databases/dishnest.db')]:
            with self.subTest(root=root), self.assertRaises(ValueError):
                persistent_paths(root, listing)

    def test_empty_or_cache_only_directory_is_not_a_recovery_snapshot(self):
        for listing in ['', './cache/test']:
            with self.subTest(listing=listing), self.assertRaises(ValueError):
                persistent_paths('/data/data/com.dishnest.app', listing)

    def test_real_owner_persistent_files_include_backup_exclusions(self):
        self.assertEqual(persistent_paths('/data/user/0/com.dishnest.app\n',
            './databases/dishnest.db\n./files/photo.jpg\n./no_backup/consent\n./cache/tmp'),
            ['./databases/dishnest.db', './files/photo.jpg', './no_backup/consent'])
