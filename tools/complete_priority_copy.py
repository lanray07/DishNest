"""Complete public-copy drafts only. No app data, paid API, installation or publication.

Uses the existing opt-in translation workflow for draft copy. Authored navigation,
brand protection, exact voice hints and plural categories take precedence. Native
review remains a separate release gate.
"""
import argparse
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from translation_drafts import ROOT, translate, android

LOCALES = {
    'ja': ('ja', 'ja', 'ホーム|レシピ|献立|買い物|食材庫', '作り方', '材料', '次の手順 · 前の手順 · 繰り返し · 材料 · 調理を終了 · タイマー5分'),
    'ko': ('ko', 'ko', '홈|레시피|식단|장보기|식료품 보관함', '조리법', '재료', '다음 단계 · 이전 단계 · 다시 읽기 · 재료 · 요리 종료 · 남은 시간 · 타이머 일시 정지 · 타이머 5분'),
    'zh-Hans': ('b+zh+Hans', 'zh-CN', '首页|食谱|餐食计划|购物清单|食材库', '做法', '食材', '下一步 · 上一步 · 重复 · 食材 · 结束烹饪 · 计时器5分钟'),
    'zh-Hant': ('b+zh+Hant', 'zh-TW', '首頁|食譜|餐食計畫|購物清單|食材庫', '做法', '食材', '下一步 · 上一步 · 重複 · 食材 · 結束烹飪 · 計時器5分鐘'),
    'tr': ('tr', 'tr', 'Ana sayfa|Tarifler|Yemek planı|Alışveriş|Kiler', 'Hazırlanışı', 'Malzemeler', 'Sonraki adım · önceki adım · tekrarla · malzemeler · pişirmeyi bitir · zamanlayıcı 5 dakika'),
    'id': ('in', 'id', 'Beranda|Resep|Rencana makan|Belanja|Persediaan', 'Cara membuat', 'Bahan', 'Langkah berikutnya · langkah sebelumnya · ulangi · bahan · selesai memasak · timer 5 menit'),
    'sv': ('sv', 'sv', 'Hem|Recept|Matplanering|Inköp|Skafferi', 'Gör så här', 'Ingredienser', 'Nästa steg · föregående steg · upprepa · ingredienser · avsluta matlagningen · timer 5 minuter'),
}
ENTRY_HINTS={
    'ja':('材料 · 1行に1つ（例：200 g 小麦粉）','作り方 · 1行に1手順'),
    'ko':('재료 · 한 줄에 하나씩 (예: 200 g 밀가루)','조리법 · 한 줄에 한 단계'),
    'zh-Hans':('食材 · 每行一项（例如：200 g 面粉）','做法 · 每行一个步骤'),
    'zh-Hant':('食材 · 每行一項（例如：200 g 麵粉）','做法 · 每行一個步驟'),
    'tr':('Malzemeler · her satıra bir malzeme (ör. 200 g un)','Hazırlanışı · her satıra bir adım'),
    'id':('Bahan · satu per baris (mis. 200 g tepung)','Cara membuat · satu langkah per baris'),
    'sv':('Ingredienser · en per rad (t.ex. 200 g mjöl)','Gör så här · ett steg per rad'),
}


def protected_translation(language, source):
    brands = []
    def brand(match):
        token = f'QZX7B{len(brands)}X9Q'
        brands.append((token, match.group()))
        return token
    safe = re.sub(r'DishNest(?: Premium)?', brand, source, flags=re.I)
    slots = []
    def slot(match):
        token = f'QZX7S{len(slots)}X9Q'
        slots.append((token, match.group()))
        return token
    safe = re.sub(r'%(?:\d+\$)?[sdf]', slot, safe)
    result = translate(language, safe)
    for token, value in [*brands, *slots]:
        if result.count(token) != 1:
            raise ValueError(f'Translation damaged protected token for {language}: {token}; public draft={result[:200]!r}')
        result = result.replace(token, value)
    if not result.strip():
        raise ValueError('Empty translated copy')
    return result


def resources():
    source = {n.get('name'): (n.text or '').replace("\\'", "'").replace('\\n', '\n')
              for n in ET.parse(ROOT/'app/src/main/res/values/strings.xml').getroot().findall('string')}
    for tag, (qualifier, language, navigation, method, ingredients, voice) in LOCALES.items():
        file = ROOT/f'app/src/main/res/values-{qualifier}/strings.xml'
        tree = ET.parse(file)
        authored = dict(zip(['nav_home','nav_recipes','nav_plan','nav_shop','nav_pantry'],navigation.split('|')))
        authored.update(method_heading=method, ui_ingredients_87675d=ingredients, voice_examples=voice)
        authored.update(dict(zip(['ui_ingredients_one_per_line_e_g_200_d4d092','ui_method_one_step_per_line_322349'],ENTRY_HINTS[tag])))
        changed = 0
        for node in tree.getroot().findall('string'):
            key = node.get('name')
            original = source[key]
            if key in authored:
                value = authored[key]
            elif re.search(r'dishnest', original, re.I):
                expected=re.findall(r'DishNest(?: Premium)?',original,re.I)
                actual=re.findall(r'DishNest(?: Premium)?',node.text or '',re.I)
                if [v.lower() for v in expected]==[v.lower() for v in actual] and (node.text or '').strip():
                    continue
                value = original if original in ('DishNest', 'DishNest Premium') else protected_translation(language, original)
            elif not (node.text or '').strip():
                value = protected_translation(language, original)
            else:
                continue
            node.text = value
            changed += 1
        # Re-encode text once using the same Android escaping rules as the generator.
        output = ['<resources>']
        for node in tree.getroot():
            if node.tag == 'string':
                value = node.text or ''
                if node.get('name') not in authored and not re.search(r'dishnest',source.get(node.get('name'),''),re.I):
                    value = value.replace("\\'", "'").replace('\\"','"').replace('\\n','\n').replace('\\\\','\\')
                attrs = ' formatted="false"' if node.get('formatted') == 'false' else ''
                output.append(f'    <string name="{node.get("name")}"{attrs}>{android(value)}</string>')
            else:
                output.append(ET.tostring(node, encoding='unicode'))
        output.append('</resources>')
        file.write_text('\n'.join(output)+'\n',encoding='utf-8')
        print(f'Reviewed {tag}: {changed} brand/navigation/voice entries corrected',flush=True)


def visuals():
    base = json.loads((ROOT/'marketing/visual-localization.json').read_text(encoding='utf-8'))['en-GB']
    result = {}
    def localize(value, language, key=None):
        if key=='category':return next(spec[4] for spec in LOCALES.values() if spec[1]==language)
        if isinstance(value,str):return protected_translation(language,value)
        if isinstance(value,list):return [localize(item,language) for item in value]
        if isinstance(value,dict):return {key:localize(item,language,key) for key,item in value.items()}
        return value
    file = ROOT/'marketing/priority-visual-copy.json'
    if file.exists():result=json.loads(file.read_text(encoding='utf-8'))
    for tag, (_,language,*_) in LOCALES.items():
        if tag in result:continue
        result[tag]=localize(base,language)
        result[tag]['native_language_approved']=False
        file.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('Prepared localized screenshot copy and isolated sample records:',tag,flush=True)


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--generate',action='store_true')
    args=parser.parse_args()
    if not args.generate:parser.error('Public-copy draft generation requires explicit --generate')
    resources()
    visuals()
