import unittest
from xml.etree.ElementTree import Element

from local_settings_evidence import capture_from_suite


class PickerCaptureTest(unittest.TestCase):
    def test_only_the_recorded_suite_window_counts(self):
        suite = Element('testsuite', timestamp='1970-01-01T00:01:00Z', time='10')
        self.assertFalse(capture_from_suite(suite, 58))
        self.assertTrue(capture_from_suite(suite, 59))
        self.assertTrue(capture_from_suite(suite, 65))
        self.assertTrue(capture_from_suite(suite, 71))
        self.assertFalse(capture_from_suite(suite, 72))

    def test_invalid_windows_cannot_approve_a_capture(self):
        for duration in ('inf', 'nan', '-1', '0'):
            suite = Element('testsuite', timestamp='1970-01-01T00:01:00Z', time=duration)
            self.assertFalse(capture_from_suite(suite, 60))
        suite = Element('testsuite', timestamp='1970-01-01T00:01:00', time='10')
        self.assertFalse(capture_from_suite(suite, 65))
