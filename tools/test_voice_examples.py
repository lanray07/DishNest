from unittest import TestCase
from unittest.mock import patch
import voice_examples as voice


class VoiceExamplesTest(TestCase):
    def test_localized_examples_match_production_parser(self):
        self.assertTrue(voice.verify())

    def test_discard_only_instruction_prefix(self):
        examples = voice.cases('fr', 'Essayez : a · b · c · d · e · f')
        self.assertEqual(examples[0], 'fr\tNext\ta\n')
        self.assertEqual(examples[-1], 'fr\tTimer\tf\n')

    def test_missing_and_injected_examples_rejected(self):
        for text in ['a · b', 'a · b · c · d · e · ', 'a · b · c · d · e · f\tg']:
            with self.assertRaises(ValueError):
                voice.cases('en-US', text)
        with self.assertRaises(ValueError):
            voice.cases('ko-KR', 'a · b · c · d · e · f')

    def test_partial_report_rejected(self):
        with patch.object(voice, 'check', return_value={'passed': True}):
            self.assertFalse(voice.verify())
