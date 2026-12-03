"""Apply authored billing language; no network, pricing change or legal certification."""
import argparse
import json
import re
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'localisation/authored/billing-terms.json'
QUALIFIERS = {'en-GB':'en-rGB','en-US':'en-rUS','pt-BR':'pt-rBR','pt-PT':'pt-rPT',
              'zh-Hans':'b+zh+Hans','zh-Hant':'b+zh+Hant','id':'in'}

def android_text(value):
    return escape(value).replace("'", "\\'").replace('"', '\\"')

def replace_terms(xml, value):
    pattern=r'(<string name="premium_terms">).*?(</string>)'
    updated,count=re.subn(pattern,lambda m:m[1]+android_text(value)+m[2],xml,flags=re.S)
    if count != 1:
        raise ValueError('Exactly one billing-terms resource required')
    alias=r'(<string name="ui_no_store_prices_free_trials_or_p_dbbbec"[^>]*>).*?(</string>)'
    updated,alias_count=re.subn(alias,lambda m:m[1]+android_text(value)+m[2],updated,flags=re.S)
    if alias_count > 1:
        raise ValueError('Duplicate legacy billing disclosure')
    return updated

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--write',action='store_true');args=parser.parse_args()
    terms=json.loads(SOURCE.read_text(encoding='utf-8'))['locales']
    files={ROOT/f'app/src/main/res/values-{QUALIFIERS.get(tag,tag)}/strings.xml':value for tag,value in terms.items()}
    files[ROOT/'app/src/main/res/values/strings.xml']=terms['en-GB']
    stale=[]
    for path,value in files.items():
        current=path.read_text(encoding='utf-8');updated=replace_terms(current,value)
        if current != updated:
            stale.append(path.relative_to(ROOT).as_posix())
            if args.write:path.write_text(updated,encoding='utf-8')
    print(json.dumps({'authoredLocaleVariants':len(terms),'updatedOrStale':len(stale),'legalApproval':False}))
    if stale and not args.write:raise SystemExit(1)
