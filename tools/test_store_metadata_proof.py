import copy
import unittest

from store_metadata_proof import FIELDS, copy_digest, matches


class StoreMetadataProofTest(unittest.TestCase):
    def setUp(self):
        self.listing = dict(locale='ja-JP', title='DishNest', short_description='短い説明',
            full_description='詳しい説明', feature_bullets=['献立'], keywords=['レシピ'],
            title_pronunciation='ディッシュネスト')
        self.proof = dict(nativeLanguageApproval=False, legalApproval=False,
            publicSubmission=False, locales=[dict(locale='ja-JP', matchedAfterReload=True,
                fieldsCompared=FIELDS + ['title_pronunciation'], copySha256=copy_digest(self.listing))])

    def test_exact_observation_is_valid_but_changed_copy_is_stale(self):
        self.assertTrue(matches(self.listing, self.proof))
        for field in FIELDS + ['title_pronunciation']:
            changed = copy.deepcopy(self.listing)
            changed[field] = ['changed'] if isinstance(changed[field], list) else 'changed'
            self.assertFalse(matches(changed, self.proof), field)

    def test_missing_or_duplicate_observations_are_rejected(self):
        self.assertFalse(matches(self.listing, {}))
        self.proof['locales'] *= 2
        self.assertFalse(matches(self.listing, self.proof))

    def test_unreloaded_observation_or_inferred_approval_is_rejected(self):
        self.proof['locales'][0]['matchedAfterReload'] = False
        self.assertFalse(matches(self.listing, self.proof))
        self.proof['locales'][0]['matchedAfterReload'] = True
        self.proof['nativeLanguageApproval'] = True
        self.assertFalse(matches(self.listing, self.proof))
