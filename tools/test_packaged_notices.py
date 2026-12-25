import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import warnings
from zipfile import ZipFile

import verify_packaged_notices as audit


class PackagedNotices(unittest.TestCase):
    def test_actual_signed_apks_and_dependency_evidence(self):
        report = audit.read(audit.REPORT)
        self.assertTrue(audit.verify(report))
        self.assertIn(audit.PRODUCTION, report['apkSha256'])
        self.assertIn(audit.PUBLISHER, report['apkSha256'])
        self.assertEqual(len(report['apkSha256']), 5)

    def test_report_cannot_grant_approval(self):
        for field in ('publisherLegalApproval', 'proprietaryAmazonTermsApproval'):
            self.assertFalse(audit.verify({'passed': True, field: True}))

    def test_changed_report_rejected(self):
        report = audit.read(audit.REPORT)
        with patch.object(audit, 'inspect', return_value=report):
            for field in ('productionRuntimeSha256', 'resolvedDependencyCount', 'originalNoticeFiles'):
                self.assertFalse(audit.verify({**report, field: None}))
            subset = dict(report['apkSha256'])
            del subset[audit.PRODUCTION]
            self.assertFalse(audit.verify({**report, 'apkSha256': subset}))

    def test_runtime_inventory_preserves_multiplicity_and_coordinates(self):
        rows = audit.read(audit.RESOLVED)
        reviewed = audit.read(audit.ROOT / 'docs/dependencies/runtime-inventory.json')['components']
        self.assertGreater(audit.check_components(rows[::-1], reviewed), 0)
        for changed in ([], rows[1:], rows + rows[:1]):
            with self.assertRaises(ValueError):
                audit.check_components(changed, reviewed)
        for field in ('group', 'name', 'version', 'file', 'sha256'):
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit.check_components([{**rows[0], field: 'different'}, *rows[1:]], reviewed)
        with self.assertRaises(ValueError):
            audit.check_components(rows, [{**reviewed[0], 'licenses': []}, *reviewed[1:]])

    def test_notice_must_be_unique_and_byte_identical(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'fixture.apk'
            for contents in ([], [b'altered'], [b'original', b'original']):
                with warnings.catch_warnings(), ZipFile(path, 'w') as archive:
                    warnings.filterwarnings('ignore', message='Duplicate name:')
                    for value in contents:
                        archive.writestr('assets/third-party-notices.txt', value)
                with self.assertRaises(ValueError):
                    audit.check_apk(path, b'original')
