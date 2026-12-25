import json
import unittest

from build_evidence import ROOT, digest
from run_fire_navigation_locales import KEYS, TAGS, labels


class FireNavigationEvidenceTest(unittest.TestCase):
    def test_observations_match_current_binary_and_controller(self):
        report = json.loads((ROOT / 'artifacts/fire-navigation-locales.json').read_text())
        self.assertEqual(report['package'], 'com.dishnest.app.qa')
        self.assertEqual(report['controllerSha256'], digest(ROOT / 'tools/run_fire_navigation_locales.py'))
        self.assertEqual(report['apkSha256'], digest(ROOT / 'app/build/outputs/apk/qa/app-qa.apk'))
        for field in ('passed', 'qaPreferenceRestored', 'ownerFilesUnchanged'):
            self.assertIs(report[field], True)
        for field in ('pickerTested', 'screenReaderTested', 'nativeReview'):
            self.assertIs(report[field], False)
        self.assertEqual(len(set(TAGS)), 19)
        self.assertEqual(set(report['locales']), set(TAGS))
        for tag in TAGS:
            with self.subTest(locale=tag):
                self.assertEqual(report['locales'][tag], {'missing': [], 'matched': 6})
                strings = labels(tag)
                self.assertEqual(set(strings), set(KEYS))
                self.assertEqual(len(set(strings.values())), 6)
                self.assertTrue(all(s.strip() for s in strings.values()))
