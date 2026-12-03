"""Prevent release/test profile confusion before any signing or upload."""
import copy
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from production_candidate_evidence import ENDPOINT, ROOT, check_config, check_packaged_config, dex_build_config, inspect, production_profile


class ProductionProfileTest(unittest.TestCase):
    def setUp(self):
        self.deployment = {'plan': 'Workers Free', 'paid_upgrade': False, 'deployment_authorized': True, 'free_plan_ui_verified': True,
                           'checks': [{'profile': 'production', 'endpoint': ENDPOINT, 'public_key': 'production-key'},
                                      {'profile': 'sandbox', 'public_key': 'sandbox-key'}]}
        self.lat = {'public_key': 'lat-key'}

    def test_rejects_paid_unapproved_ambiguous_or_test_service(self):
        self.assertEqual(production_profile(self.deployment, self.lat)['endpoint'], ENDPOINT)
        for name in ['paid', 'unknown_cost', 'unapproved', 'unverified_plan', 'duplicate', 'lat_endpoint', 'sandbox_key', 'lat_key', 'empty_key']:
            changed = copy.deepcopy(self.deployment)
            if name == 'paid': changed['plan'] = 'Workers Paid'
            if name == 'unknown_cost': del changed['paid_upgrade']
            if name == 'unapproved': changed['deployment_authorized'] = False
            if name == 'unverified_plan': changed['free_plan_ui_verified'] = False
            if name == 'duplicate': changed['checks'].append(changed['checks'][0].copy())
            if name == 'lat_endpoint': changed['checks'][0]['endpoint'] = ENDPOINT.replace('verifier.', 'verifier-lat.')
            if name == 'sandbox_key': changed['checks'][0]['public_key'] = 'sandbox-key'
            if name == 'lat_key': changed['checks'][0]['public_key'] = 'lat-key'
            if name == 'empty_key': changed['checks'][0]['public_key'] = ''
            with self.subTest(name=name), self.assertRaises(ValueError):
                production_profile(changed, self.lat)

    def test_rejects_disabled_debug_and_misbound_build_configs(self):
        fields = {'DEBUG': False, 'APPLICATION_ID': 'com.dishnest.app', 'BUILD_TYPE': 'release',
                  'BILLING_ENABLED': True, 'BILLING_ENVIRONMENT': 'production',
                  'BILLING_VERIFY_URL': ENDPOINT, 'BILLING_PUBLIC_KEY': 'production-key'}
        def config(values):
            return '\n'.join('public static final Object ' + key + ' = ' + json.dumps(value) + ';' for key, value in values.items())
        profile = production_profile(self.deployment, self.lat)
        check_config(config(fields), profile)
        check_packaged_config(fields, profile)
        for key, value in [('DEBUG', True), ('APPLICATION_ID', 'com.dishnest.app.qa'), ('BUILD_TYPE', 'debug'),
                           ('BILLING_ENABLED', False), ('BILLING_ENVIRONMENT', 'lat'),
                           ('BILLING_VERIFY_URL', 'https://example.com'), ('BILLING_PUBLIC_KEY', 'sandbox-key')]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_config(config({**fields, key: value}), profile)
            with self.subTest(packaged_key=key), self.assertRaises(ValueError):
                check_packaged_config({**fields, key: value}, profile)
        del fields['BILLING_ENABLED']
        with self.assertRaises(ValueError):
            check_config(config(fields), profile)
        with self.assertRaises(ValueError):
            check_packaged_config(fields, profile)

    def test_actual_development_apk_cannot_be_approved_for_production(self):
        apk = ROOT / 'app/build/outputs/apk/release/app-release-unsigned.apk'
        if not apk.is_file():
            self.skipTest('Current development APK is required for the binary rejection check')
        with ZipFile(apk) as archive:
            values = [value for name in archive.namelist() if name.startswith('classes') and name.endswith('.dex')
                      if (value := dex_build_config(archive.read(name))) is not None]
        self.assertEqual(len(values), 1)
        self.assertIs(values[0]['BILLING_ENABLED'], False)
        self.assertEqual(values[0]['BILLING_ENVIRONMENT'], 'sandbox')
        with self.assertRaises(ValueError):
            check_packaged_config(values[0], production_profile(self.deployment, self.lat))

    def test_actual_signed_production_artifact_can_be_inspected_without_release_approval(self):
        if not (ROOT / 'build/production-candidate/DishNest-0.1.0-production.apk').is_file():
            self.skipTest('Build the production candidate to run its complete artifact inspection')
        report = inspect()
        self.assertTrue(report['signed'])
        self.assertTrue(report['billingEnabled'])
        self.assertEqual(report['environment'], 'production')
        self.assertEqual(report['endpoint'], ENDPOINT)
        self.assertFalse(report['productionReady'])
        self.assertFalse(report['deviceDataModified'])

    @unittest.skipUnless(os.name == 'nt', 'Windows publisher signing controller')
    def test_recorded_identity_never_creates_replacement_in_an_empty_location(self):
        with tempfile.TemporaryDirectory() as temporary:
            missing = Path(temporary) / 'missing-publisher'
            env = {key: value for key, value in os.environ.items() if key.lower() != 'psmodulepath'}
            result = subprocess.run([r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe', '-NoProfile',
                                     '-ExecutionPolicy', 'Bypass', '-File', str(ROOT / 'tools/sign_publisher_release.ps1'),
                                     '-PublisherPrivatePath', str(missing)], capture_output=True, text=True, env=env)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Recorded publisher identity exists', result.stdout + result.stderr)
            self.assertFalse(missing.exists())


if __name__ == '__main__':
    unittest.main()
