"""Validate exact-build forced-idle evidence, without approving the full device matrix."""
from build_evidence import ROOT, digest
from datetime import datetime


def verify_repeat(report):
    """Two independent idle entries, without implying a natural idle or quota pass."""
    try:
        if any(report[key] is not False for key in ('continuousIdle', 'naturalIdle',
                                                  'alarmQuotaReset', 'exactDeliveryTimeMeasured')):
            return False
        first, second = report['windows']
        if not verify(first) or not verify(second) or first['model'] != second['model']:
            return False
        gap = (datetime.fromisoformat(second['testedAt']) - datetime.fromisoformat(first['testedAt'])).total_seconds()
        if not first['observationSeconds'] <= gap <= first['observationSeconds'] + 120:
            return False
        for window in (first, second):
            if 'lastObservedPendingSeconds' in window:
                pending = window['lastObservedPendingSeconds']
                if type(pending) not in (float, int) or not 0 < pending < window['observationSeconds']:
                    return False
        return True
    except (TypeError, KeyError, ValueError, OverflowError):
        return False


def verify(report):
    if not isinstance(report, dict):
        return False
    required = ('passed', 'installedApksVerified', 'processAbsentAfterKill',
                'timerHandledBeforeVerifierRestart', 'forcedIdleRestored',
                'kitchenAndNotificationVerificationPassed', 'ordinaryDataHashesUnchanged')
    if not all(report.get(key) is True for key in required):
        return False
    if any(report.get(key) is not False for key in
           ('qaExemptFromIdle', 'ordinaryAppModified', 'paidServicesEnabled', 'privateIdentifiersStored')):
        return False
    if report.get('packageId') != 'com.dishnest.app.qa' or not str(report.get('model', '')).startswith('KF'):
        return False
    if any(report.get(key) != 'IDLE' for key in
           ('idleStateAtStart', 'idleStateBeforeSnapshot', 'idleStateAfterSnapshot')):
        return False
    bound, elapsed = report.get('observationBoundSeconds'), report.get('observationSeconds')
    if type(bound) is not int or not 35 <= bound <= 900:
        return False
    if type(elapsed) not in (int, float) or not 0 < elapsed <= bound + 30:
        return False
    try:
        return all(report.get(key) == digest(ROOT / path) for key, path in (
            ('apkSha256', 'app/build/outputs/apk/qa/app-qa.apk'),
            ('instrumentationApkSha256', 'app/build/outputs/apk/androidTest/qa/app-qa-androidTest.apk'),
            ('controllerSha256', 'tools/run_fire_doze_probe.py')))
    except OSError:
        return False
