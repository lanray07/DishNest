"""Verify the local signing recovery record without reading any private material."""
import json
from build_evidence import ROOT, digest


def verified_local_copy(record=None):
    try:
        def read(name):
            return json.loads((ROOT / 'artifacts' / name).read_text(encoding='utf-8-sig'))

        if record is None:
            record = read('publisher-recovery.json')
        candidate = read('production-candidate.json')
        certificate = read('publisher-signing.json')['certificateSha256']
        return (
            isinstance(record, dict)
            and candidate.get('signed') is True
            and record.get('format') == 'PKCS12'
            and certificate == record.get('certificateSha256') == candidate['certificateSha256']
            and record.get('controllerSha256') == digest(ROOT / 'tools/recover_publisher.ps1')
            and record.get('helperSha256') == digest(ROOT / 'tools/recovery/PublisherRecovery.java')
            and all(record.get(key) is True for key in (
                'separateLocalDisk', 'protectedAccess', 'javaPrivateKeyChallenge',
                'windowsEphemeralPrivateKeyChallenge', 'rejectedIncorrectPassword'))
            and all(record.get(key) is False for key in (
                'independentPasswordConfirmed', 'otherMachineRecoveryVerified', 'releaseApproval'))
        )
    except (OSError, TypeError, ValueError, KeyError, AttributeError):
        return False
