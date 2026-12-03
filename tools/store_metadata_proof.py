"""Check a saved console observation against its exact local public copy.

This performs no network requests and never grants language or legal approval.
"""
import hashlib
import json

FIELDS = ['title', 'short_description', 'full_description', 'feature_bullets', 'keywords']


def copy_fields(listing):
    fields = {key: listing[key] for key in FIELDS}
    if listing['locale'] == 'ja-JP':
        fields['title_pronunciation'] = listing['title_pronunciation']
    return fields


def copy_digest(listing):
    return hashlib.sha256(json.dumps(copy_fields(listing), ensure_ascii=False,
        sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def matches(listing, proof):
    try:
        rows = [row for row in proof['locales'] if row['locale'] == listing['locale']]
        return (len(rows) == 1 and rows[0]['matchedAfterReload'] is True and
            rows[0]['fieldsCompared'] == list(copy_fields(listing)) and
            rows[0]['copySha256'] == copy_digest(listing) and
            proof['nativeLanguageApproval'] is False and proof['legalApproval'] is False and
            proof['publicSubmission'] is False)
    except (KeyError, TypeError):
        return False
