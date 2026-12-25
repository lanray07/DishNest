"""Check displayed voice examples using the production build's pre-shrink Kotlin classes."""
import json
import os
import subprocess
from pathlib import Path
from xml.etree import ElementTree as ET

from build_evidence import ROOT, digest

REPORT = ROOT / 'artifacts/voice-example-checks.json'
CLASSES = ROOT / 'build/production-candidate/app/tmp/kotlin-classes/release'
RUNNER = ROOT / 'tools/CheckVoiceExamples.java'
ACTIONS = ['Next', 'Previous', 'Repeat', 'Ingredients', 'Finish']


def cases(tag, text):
    phrases = [part.strip() for part in text.split('\u00b7')]
    phrases[0] = phrases[0].split(':', 1)[-1].strip()
    actions = ACTIONS + (['TimeLeft', 'Pause'] if tag == 'ko-KR' else []) + ['Timer']
    if len(phrases) != len(actions) or any(not part or any(c in part for c in '\t\n\r') for part in phrases):
        raise ValueError('Unexpected voice example format in ' + tag)
    return [f'{tag}\t{action}\t{phrase}\n' for action, phrase in zip(actions, phrases)]


def check():
    candidate = json.loads((ROOT / 'artifacts/production-candidate.json').read_text())
    source = 'app/src/main/java/com/dishnest/app/domain/VoiceCommands.kt'
    if candidate['sourceSha256'][source] != digest(ROOT / source):
        raise ValueError('Rebuild the production parser first')
    inventory = json.loads((ROOT / 'docs/dependencies/runtime-inventory.json').read_text())
    stdlib = next(item for item in inventory['components'] if item['name'] == 'kotlin-stdlib')
    cache = Path(os.environ.get('GRADLE_USER_HOME', Path.home() / '.gradle')) / 'caches/modules-2/files-2.1'
    jars = cache / 'org.jetbrains.kotlin/kotlin-stdlib' / stdlib['version']
    jar = next(path for path in jars.glob('*/' + stdlib['file']) if digest(path) == stdlib['sha256'])
    locales = json.loads((ROOT / 'localisation/website-help.json').read_text(encoding='utf-8'))
    qualifiers = {tag: data['qualifier'] for tag, data in locales.items()}
    qualifiers.update({'en-GB': 'en-rGB', 'fr': 'fr'})
    if len(qualifiers) != 19:
        raise ValueError('Missing voice locales')
    evidence = {}
    examples = []
    for tag, qualifier in qualifiers.items():
        relative = f'app/src/main/res/values-{qualifier}/strings.xml'
        xml = ROOT / relative
        if digest(xml) != candidate['sourceSha256'][relative]:
            raise ValueError('Stale production strings for ' + tag)
        text = ET.parse(xml).findtext("string[@name='voice_examples']")
        batch = cases(tag, text)
        evidence[tag] = dict(examples=len(batch), resourceSha256=digest(xml))
        examples.extend(batch)
    java = Path(os.environ.get('JAVA_HOME', 'C:/Program Files/Microsoft/jdk-17.0.20.101-hotspot')) / 'bin/java.exe'
    proc = subprocess.run([java, '-cp', os.pathsep.join(map(str, (CLASSES, jar))), RUNNER],
                          input=''.join(examples), capture_output=True, text=True, encoding='utf-8', timeout=90)
    if proc.returncode or proc.stdout.strip() != str(len(examples)):
        raise ValueError('Voice command validation failed ' + proc.stderr[:600])
    classes = {p.name: digest(p) for p in sorted((CLASSES / 'com/dishnest/app/domain').glob('Voice*.class'))}
    return dict(passed=True, versionCode=candidate['versionCode'], apkSha256=candidate['apkSha256'],
                locales=evidence, commandsChecked=len(examples), timerSeconds=300,
                parserSourceSha256=candidate['sourceSha256'][source], classHashes=classes,
                runnerSha256=digest(RUNNER), controllerSha256=digest(Path(__file__)),
                microphoneTested=False, ttsPlaybackTested=False, nativeReview=False,
                scope='Resource text parsed by pre-shrink production JVM classes, without audio or device input')


def verify():
    try:
        return json.loads(REPORT.read_text()) == check()
    except (ValueError, OSError, KeyError, StopIteration, AttributeError, subprocess.SubprocessError, ET.ParseError):
        return False


if __name__ == '__main__':
    result = check()
    REPORT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(result['commandsChecked'], 'examples passed in', len(result['locales']), 'variants')
