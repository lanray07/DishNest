"""Validate localized exports and bind them to exact captions and Compose captures."""
from pathlib import Path
import hashlib
import json
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def upload_changes(upload, current, icons):
    """Validate a historical receipt against itself, then compare with current art."""
    assert len(upload['screenshots']) == len(set(upload['screenshots'])) == 8
    recorded = {row['id']: row['sha256'] for row in upload['local_files_sha256']}
    assert len(recorded) == len(upload['local_files_sha256']) and set(recorded) == set(current)
    saved = {row['id']: row['sha256'] for row in upload['saved_asset_sha256']}
    historical = {key: value for key, value in recorded.items() if key != 'promo'}
    historical.update(icons)
    historical['tablet_promotional_image'] = recorded['promo']
    assert len(saved) == len(upload['saved_asset_sha256']) and saved == historical, 'Historical Amazon receipt bytes differ'
    return sorted(key for key in current if recorded[key] != current[key])


def console_proof_matches(proof, uploads, receipt_sha, manifest_sha, observation_sha, readback=None):
    """A saved browser observation is evidence for its exact files, not a live query."""
    try:
        if proof.get('schemaVersion', 1) not in (1, 2):
            return False
        observation = proof['renderedReadback'] if proof.get('schemaVersion') == 2 else proof['screenshot']
        if (proof['receiptSha256'] != receipt_sha or proof['manifestSha256'] != manifest_sha or
                observation['sha256'] != observation_sha or not proof.get('checkedAt') or
                proof.get('localFileMatchVerified') is not True or
                any(proof.get(k) is not False for k in ('nativeLanguageApproved', 'appDataAccessed',
                    'paidServicesEnabled', 'publicSubmissionPerformed', 'deploymentPerformed'))):
            return False
        if set(proof['locales']) != {row['locale'] for row in uploads['locales']}:
            return False
        if proof.get('schemaVersion') == 2 and (not isinstance(readback, dict) or
                readback.get('privateDataIncluded') is not False or not readback.get('checkedAt') or
                set(readback.get('locales', {})) != set(proof['locales'])):
            return False
        for row in uploads['locales']:
            saved = proof['locales'][row['locale']]
            if (saved['persisted_after_reload'] is not True or saved['saved_files_match'] is not True or
                    saved['problems'] != [] or saved['screenshots'] != row['screenshots'] or
                    saved['screenshot_order'] != [f'{i:02}' for i in range(1, 9)]):
                return False
            assets = {item['id']: item['sha256'] for item in saved['assets']}
            if len(assets) != len(saved['assets']) or assets != {
                    item['id']: item['sha256'] for item in row['saved_asset_sha256']}:
                return False
            if proof.get('schemaVersion') == 2:
                observed = readback['locales'][row['locale']]
                order = ['tablet_large_icon', 'tablet_small_icon', *[f'{i:02}' for i in range(1, 9)], 'tablet_promotional_image']
                if (observed['selectedLocale'] != row['locale'] or observed['afterPageReload'] is not True or
                        observed['screenshots'] != row['screenshots'] or
                        [item['id'] for item in observed['orderedAssets']] != order or
                        len({item['inventoryAssetId'] for item in observed['orderedAssets']}) != 11 or
                        {item['id']: item['savedSha256'] for item in observed['orderedAssets']} != assets):
                    return False
        return True
    except (KeyError, TypeError, AttributeError):
        return False

def verify():
    copies = json.loads((ROOT/'marketing/visual-localization.json').read_text(encoding='utf-8'))
    manifest = json.loads((ROOT/'marketing/screenshots/localized/manifest.json').read_text(encoding='utf-8'))
    expected = {(locale, screen) for locale in copies for screen in [*map(lambda i: f'{i:02}', range(1, 9)), 'promo']}
    assert {(item['locale'], item['id']) for item in manifest} == expected
    assert len(manifest) == len(expected), 'Duplicate exports'
    for item in manifest:
        output = ROOT/item['output']
        assert item['icon_sha256'] == sha(ROOT/'marketing/assets/icon-512.png'), output
        assert item['renderer_sha256'] == sha(ROOT/'tools/prepare_visual_renderer.py'), output
        assert item['copy_sha256'] == sha(ROOT/'marketing/visual-localization.json'), output
        image = Image.open(output)
        assert image.size == ((1024, 500) if item['id'] == 'promo' else (1920, 1200)), output
        assert image.mode in {'RGB', 'RGBA'}, output
        assert sha(output) == item['sha256'], output
        assert item['overflow'] is False and item['images_loaded'] is True, output
        assert item['native_language_approved'] is False
        if item['id'] != 'promo':
            assert sha(ROOT/item['source']) == item['source_sha256'], output
            assert Image.open(ROOT/item['source']).size == (1280, 800), output
            index = int(item['id'])-1
            assert item['headline'] == copies[item['locale']]['headlines'][index], output
            assert item['subheadline'] == copies[item['locale']]['subheadlines'][index], output
    result = {'passed': True, 'locales': list(copies), 'screenshots': len(copies)*8,
              'promotional_images': len(copies), 'export_count': len(manifest),
              'copy_sha256': sha(ROOT/'marketing/visual-localization.json'),
              'capture_method': 'Production Compose UI with isolated translated sample records; Robolectric native graphics',
              'artwork_renderer': 'Local Chromium canvas with native script shaping',
              'native_language_approved': False, 'physical_device_verified': False, 'release_approved': False}
    uploads = json.loads((ROOT/'marketing/amazon-artwork-uploads.json').read_text(encoding='utf-8'))
    offered = {'en-US', 'en-GB', 'de-DE', 'es-ES', 'fr-FR', 'it-IT', 'pt-BR', 'ja-JP'}
    assert {row['locale'] for row in uploads['locales']} == offered
    assert uploads.get('verified_after_reload') is True
    assert {row['locale'] for row in uploads['verification'] if row.get('persisted_after_reload')} == offered
    for row in uploads['verification']:
        assert row.get('saved_files_match') is True, row['locale']
        assert row.get('screenshot_order') == [f'{i:02}' for i in range(1, 9)], row['locale']
        assert not row.get('problems'), row['locale']
    changed = {}
    for upload in uploads['locales']:
        source_locale = 'ja' if upload['locale'] == 'ja-JP' else upload['locale']
        current = {row['id']: row['sha256'] for row in manifest if row['locale'] == source_locale}
        changes = upload_changes(upload, current, {
            'tablet_large_icon': sha(ROOT/'marketing/assets/icon-512.png'),
            'tablet_small_icon': sha(ROOT/'marketing/assets/icon-114.png'),
        })
        if changes: changed[upload['locale']] = changes
    result['validator_sha256'] = sha(Path(__file__))
    result['manifest_sha256'] = sha(ROOT/'marketing/screenshots/localized/manifest.json')
    result['upload_history_sha256'] = sha(ROOT/'marketing/amazon-artwork-uploads.json')
    result['amazon_live_console_rechecked'] = False
    result['amazon_verification_scope'] = 'Historical saved upload receipts compared with current local artwork; no live console access'
    result['amazon_saved_console_proof_current'] = False
    proof_name = uploads.get('console_proof')
    if proof_name:
        proof_path = (ROOT / proof_name).resolve()
        assert proof_path.is_relative_to(ROOT.resolve()) and proof_path.is_file(), 'Console proof outside workspace or missing'
        proof = json.loads(proof_path.read_text(encoding='utf-8'))
        observation = proof['renderedReadback'] if proof.get('schemaVersion') == 2 else proof['screenshot']
        observation_path = (ROOT / observation['path']).resolve()
        assert observation_path.is_relative_to(ROOT.resolve()) and observation_path.is_file(), 'Console observation outside workspace or missing'
        readback = json.loads(observation_path.read_text(encoding='utf-8')) if proof.get('schemaVersion') == 2 else None
        result['amazon_saved_console_proof_current'] = console_proof_matches(
            proof, uploads, result['upload_history_sha256'], result['manifest_sha256'], sha(observation_path), readback)
        result['amazon_saved_console_checked_at'] = proof['checkedAt']
        result['amazon_saved_console_proof_sha256'] = sha(proof_path)
        if result['amazon_saved_console_proof_current']:
            result['amazon_verification_scope'] = ('Reloaded browser readback and exact saved bytes recorded at ' +
                proof['checkedAt'] + '; this validator makes no live network requests')
    result['local_assets_passed'] = True
    result['amazon_uploads_match_current_assets'] = not changed
    result['amazon_artwork_locales_historical_receipts'] = sorted(offered)
    result['amazon_artwork_locales_verified'] = sorted(offered - set(changed))
    result['amazon_artwork_updates_pending'] = changed
    result['passed'] = not changed and result['amazon_saved_console_proof_current']
    (ROOT/'artifacts/visual-localization.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result))
    return result

if __name__ == '__main__':
    if not verify()['passed']:
        raise SystemExit('Local assets pass; Amazon uploads differ from the current artwork and remain pending.')
