from copy import deepcopy
import subprocess
import unittest
from xml.etree import ElementTree as ET

import production_privacy as privacy


class ProductionPrivacy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.manifest, cls.rules = privacy.compiled_xml()

    def test_signed_apk_matches_report(self):
        self.assertTrue(privacy.verify())

    def test_unreviewed_permissions_rejected(self):
        root = deepcopy(self.manifest)
        ET.SubElement(root, 'uses-permission-sdk-23', {'android:name': 'android.permission.READ_CONTACTS'})
        with self.assertRaises(ValueError):
            privacy.check_manifest(root)

    def test_unsafe_flags_rejected(self):
        for flag in ('allowBackup', 'debuggable', 'usesCleartextTraffic', 'testOnly', 'fullBackupContent'):
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                root = deepcopy(self.manifest)
                root.find('application').set('android:' + flag, '4294967295')
                privacy.check_manifest(root)

    def test_removed_receiver_guard_rejected(self):
        root = deepcopy(self.manifest)
        receiver = next(n for n in root.findall('application/receiver')
                        if n.get('android:name') == 'com.amazon.device.iap.ResponseReceiver')
        del receiver.attrib['android:permission']
        with self.assertRaises(ValueError):
            privacy.check_manifest(root)

    def test_new_exported_service_rejected(self):
        root = deepcopy(self.manifest)
        ET.SubElement(root.find('application'), 'service',
                      {'android:name': 'Unexpected', 'android:exported': '4294967295'})
        with self.assertRaises(ValueError):
            privacy.check_manifest(root)

    def test_incomplete_backup_exclusions_rejected(self):
        for section in ('cloud-backup', 'device-transfer'):
            for change in ('remove', 'include', 'path'):
                with self.subTest(section=section, change=change), self.assertRaises(ValueError):
                    rules = deepcopy(self.rules)
                    node = rules.find(section)
                    if change == 'remove':
                        node.remove(node[0])
                    elif change == 'include':
                        node[0].tag = 'include'
                    else:
                        node[0].set('path', 'partial')
                    privacy.check_rules(rules)

    def test_worker_request_privacy(self):
        result = subprocess.run(['node', '--test', 'tools/test_worker_privacy.mjs'], cwd=privacy.ROOT,
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
