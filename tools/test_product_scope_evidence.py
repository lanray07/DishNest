import copy
import json
import unittest
import xml.etree.ElementTree as ET
from product_scope_evidence import REPORT, passed_suite, verify

class CoreProductEvidenceTest(unittest.TestCase):
    def test_skipped_or_missing_cases_cannot_be_counted_as_executed(self):
        for xml in ['<testsuite tests="0"/>', '<testsuite tests="2"><testcase/></testsuite>',
                    '<testsuite tests="1"><testcase><skipped/></testcase></testsuite>',
                    '<testsuite tests="1" errors="1"><testcase/></testsuite>']:
            with self.subTest(xml=xml):
                self.assertFalse(passed_suite(ET.fromstring(xml)))
        self.assertTrue(passed_suite(ET.fromstring('<testsuite tests="1"><testcase name="executed"/></testsuite>')))

    def test_current_implementation_proof_does_not_approve_release(self):
        report=json.loads(REPORT.read_text(encoding='utf-8'))
        self.assertTrue(verify(report))
        self.assertFalse(report['releaseApproved'])
        self.assertFalse(report['actualProductionPurchasesApproved'])

    def test_tampered_source_or_release_claim_is_rejected(self):
        report=json.loads(REPORT.read_text(encoding='utf-8'))
        for key,value in [('releaseApproved',True), ('sourceSha256',{}), ('appLocaleVariants',12)]:
            changed=copy.deepcopy(report);changed[key]=value
            with self.subTest(key=key):
                self.assertFalse(verify(changed))
