"""Create a loopback-only, visible review sheet of public listing drafts."""
import html
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/store-review'

def prepare():
    OUT.mkdir(parents=True,exist_ok=True)
    sections=[]
    fields=['title','short_description','full_description','feature_bullets','keywords']
    for path in sorted((ROOT/'marketing').glob('listing-*.json')):
        listing=json.loads(path.read_text(encoding='utf-8'))
        controls=[]
        for field in fields:
            value=listing[field]
            if isinstance(value,list):value='\n'.join(value)
            controls.append('<label>'+field+'<textarea readonly data-field="'+field+'">'+html.escape(value)+'</textarea></label>')
        sections.append('<article data-locale="'+html.escape(listing['locale'])+'"><h2>'+html.escape(listing['locale'])+'</h2>'+''.join(controls)+'</article>')
    page='<!doctype html><html lang="en"><meta charset="utf-8"><title>DishNest listing draft review</title><style>body{max-width:1100px;margin:30px auto;font:16px sans-serif;background:#faf7f0;color:#29312d}article{padding:24px;margin:20px 0;background:white;border:1px solid #d8ded2}label{display:block;margin:15px 0}textarea{display:block;width:100%;min-height:100px;white-space:pre-wrap;font:16px sans-serif}textarea[data-field=full_description]{min-height:420px}</style><h1>DishNest listing draft review</h1><p>Public draft copy only. Native-language and legal approval remain pending. This page does not upload, publish, deploy or access private app data.</p>'+''.join(sections)+'</html>'
    (OUT/'index.html').write_text(page,encoding='utf-8')
    print('Prepared '+str(len(sections))+' public listing drafts at loopback review directory.')

if __name__=='__main__':prepare()
