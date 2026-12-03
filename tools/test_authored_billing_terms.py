import json
import unittest
import xml.etree.ElementTree as ET
from apply_billing_terms import SOURCE, replace_terms
from localize import LOCALES

class AuthoredBillingTermsTest(unittest.TestCase):
    def test_every_locale_has_billing_context_without_court_trial_terms(self):
        terms=json.loads(SOURCE.read_text(encoding='utf-8'))['locales']
        self.assertEqual(set(terms),set(LOCALES))
        for locale,text in terms.items():
            self.assertIn('Amazon',text,locale);self.assertIn('DishNest',text,locale)
            for wrong in ['Gerichtsverhandlung','processo','proces beloofd','duruşma','rättegång']:
                self.assertNotIn(wrong.lower(),text.lower(),locale)

    def test_resource_overlay_preserves_other_copy_and_android_escaping(self):
        source='<resources><string name="other">Keep %1$s</string><string name="premium_terms">old</string><string name="ui_no_store_prices_free_trials_or_p_dbbbec" formatted="false">old duplicate</string></resources>'
        result=replace_terms(source,"A trial's price & period")
        self.assertIn('Keep %1$s',result)
        self.assertIn("trial\\'s",result)
        self.assertEqual(ET.fromstring(result).find('string[@name="premium_terms"]').text,"A trial\\'s price & period")
        self.assertEqual(ET.fromstring(result).find('string[@name="ui_no_store_prices_free_trials_or_p_dbbbec"]').text,"A trial\\'s price & period")

    def test_missing_or_duplicate_terms_are_rejected(self):
        for source in ['<resources/>','<resources><string name="premium_terms">a</string><string name="premium_terms">b</string></resources>']:
            with self.assertRaises(ValueError):replace_terms(source,'correct')
