"""Prepare localized production-copy drafts; never contact or submit to a store."""
import copy
import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OLD=['en-GB','en-US','de-DE','es-ES','fr-FR','it-IT','nl-NL','pl-PL','pt-BR','pt-PT']
FOOTERS={
 'en-GB':'The free edition includes up to 25 recipes and one meal plan. Premium unlocks more recipes, imports, templates, extra plans and combined-plan shopping. Choose a lifetime purchase or a monthly or annual subscription. Subscriptions renew until cancelled through Amazon. Amazon shows the local price and billing period before you confirm. No free trial is promised.',
 'en-US':'The free edition includes up to 25 recipes and one meal plan. Premium unlocks more recipes, imports, templates, extra plans and combined-plan shopping. Choose a lifetime purchase or a monthly or annual subscription. Subscriptions renew until canceled through Amazon. Amazon shows the local price and billing period before you confirm. No free trial is promised.',
 'de-DE':'Die kostenlose Version umfasst bis zu 25 Rezepte und einen Speiseplan. Premium bietet mehr Rezepte, Importe, Vorlagen, zusätzliche Pläne und gemeinsame Einkaufslisten für mehrere Pläne. Wählen Sie einen einmaligen Lifetime-Kauf oder ein Monats- oder Jahresabo. Abos verlängern sich bis zur Kündigung über Amazon. Preis und Abrechnungszeitraum werden vor der Bestätigung angezeigt. Eine kostenlose Testphase wird nicht versprochen.',
 'es-ES':'La versión gratuita incluye hasta 25 recetas y un plan de comidas. Premium permite guardar más recetas, importar, usar plantillas, crear planes adicionales y combinar listas. Elige una compra de acceso de por vida o una suscripción mensual o anual. Las suscripciones se renuevan hasta que las canceles en Amazon. Amazon muestra el precio local y el periodo antes de confirmar. No se promete una prueba gratuita.',
 'fr-FR':'La version gratuite comprend jusqu’à 25 recettes et un planning de repas. Premium débloque davantage de recettes, les imports, les modèles, des plannings supplémentaires et leurs listes de courses combinées. Choisissez un achat à vie ou un abonnement mensuel ou annuel. Les abonnements se renouvellent jusqu’à leur résiliation via Amazon. Le prix local et la période sont affichés avant confirmation. Aucun essai gratuit n’est promis.',
 'it-IT':'La versione gratuita include fino a 25 ricette e un piano pasti. Premium offre più ricette, importazioni, modelli, piani aggiuntivi e liste della spesa combinate. Scegli un acquisto a vita oppure un abbonamento mensile o annuale. Gli abbonamenti si rinnovano fino alla cancellazione tramite Amazon. Il prezzo locale e il periodo vengono mostrati prima della conferma. Non è promesso un periodo di prova gratuito.',
 'nl-NL':'De gratis versie bevat maximaal 25 recepten en één maaltijdplan. Premium biedt meer recepten, importeren, sjablonen, extra plannen en gecombineerde boodschappenlijsten. Kies een eenmalige aankoop voor levenslange toegang of een maand- of jaarabonnement. Abonnementen worden verlengd tot je ze via Amazon opzegt. Amazon toont de lokale prijs en betaalperiode vóór bevestiging. Er wordt geen gratis proefperiode beloofd.',
 'pl-PL':'Wersja bezpłatna obejmuje do 25 przepisów i jeden plan posiłków. Premium umożliwia zapis większej liczby przepisów, import, szablony, dodatkowe plany i łączone listy zakupów. Wybierz jednorazowy zakup dostępu dożywotniego albo subskrypcję miesięczną lub roczną. Subskrypcje odnawiają się do anulowania w Amazon. Cena lokalna i okres rozliczeniowy są widoczne przed potwierdzeniem. Nie obiecujemy bezpłatnego okresu próbnego.',
 'pt-BR':'A versão gratuita inclui até 25 receitas e um plano de refeições. O Premium oferece mais receitas, importações, modelos, planos adicionais e listas de compras combinadas. Escolha uma compra de acesso vitalício ou uma assinatura mensal ou anual. As assinaturas se renovam até o cancelamento pela Amazon. O preço local e o período são exibidos antes da confirmação. Não há promessa de teste gratuito.',
 'pt-PT':'A versão gratuita inclui até 25 receitas e um plano de refeições. O Premium permite guardar mais receitas, importar, usar modelos, criar planos adicionais e combinar listas de compras. Escolha uma compra de acesso vitalício ou uma subscrição mensal ou anual. As subscrições renovam-se até ao cancelamento através da Amazon. O preço local e o período são apresentados antes da confirmação. Não é prometido um período experimental gratuito.',
}
NOTES={
 'en-GB':'System dark mode, expanded language choices and improved large-text cooking controls. Clearer touch fallback when speech recognition is unavailable.',
 'en-US':'System dark mode, expanded language choices and improved large-text cooking controls. Clearer touch fallback when speech recognition is unavailable.',
 'de-DE':'System-Dunkelmodus, zusätzliche Sprachen und verbesserte Kochansicht bei großer Schrift. Klarere Touch-Alternative ohne verfügbare Spracherkennung.',
 'es-ES':'Modo oscuro del sistema, más idiomas y mejores controles de cocina con texto grande. Alternativa táctil más clara cuando no hay reconocimiento de voz.',
 'fr-FR':'Mode sombre du système, davantage de langues et commandes de cuisine améliorées en grands caractères. Alternative tactile plus claire sans reconnaissance vocale.',
 'it-IT':'Tema scuro di sistema, più lingue e controlli di cucina migliorati con testo grande. Alternativa tattile più chiara senza riconoscimento vocale.',
 'nl-NL':'Donkere systeemmodus, meer talen en verbeterde kookbediening bij grote tekst. Duidelijker aanraakalternatief zonder spraakherkenning.',
 'pl-PL':'Systemowy tryb ciemny, więcej języków i lepsze sterowanie gotowaniem przy dużej czcionce. Czytelniejsza obsługa dotykowa bez rozpoznawania mowy.',
 'pt-BR':'Modo escuro do sistema, mais idiomas e controles de preparo melhores com texto grande. Alternativa por toque mais clara sem reconhecimento de voz.',
 'pt-PT':'Modo escuro do sistema, mais idiomas e melhores controlos de cozinha com texto grande. Alternativa tátil mais clara sem reconhecimento de voz.',
}
# locale, app-copy key, Android qualifier, title, short description, introduction, free-tier copy, keywords, release notes
NEW=[
 ('ar','ar','ar','DishNest - وصفات وتخطيط وجبات وقائمة تسوق',
  'احفظ وصفاتك، وخطّط لوجبات الأسبوع، وأنشئ قائمة التسوق وتابع مخزون المطبخ. اقرأ وصفاتك المحفوظة دون إنترنت واطبخ خطوة بخطوة.',
  'اجمع وصفاتك وصورها وملاحظاتك في مكان واحد. يساعدك DishNest على تنظيم وجباتك وقائمة التسوق ومخزون المطبخ، مع الاحتفاظ ببيانات المطبخ على جهازك.',
  'تشمل النسخة المجانية حتى 25 وصفة وخطة وجبات واحدة. يتيح Premium المزيد من الوصفات والاستيراد والقوالب والخطط الإضافية ودمج قوائم التسوق. اختر شراء الوصول مدى الحياة أو اشتراكًا شهريًا أو سنويًا. تحقّق من عرض Amazon وسعره قبل التأكيد.',
  ['وصفات','كتاب وصفات','تخطيط وجبات','قائمة تسوق','مخزون المطبخ','طبخ','مؤقت مطبخ','وصفات دون إنترنت'],
  'الوضع الداكن حسب إعداد النظام، ومزيد من اللغات، وتحسين أدوات الطهي مع النص الكبير. توضيح بديل اللمس عند عدم توفر التعرف على الكلام.'),
 ('hi-IN','hi','hi','DishNest - रेसिपी और भोजन योजना',
  'रेसिपी सहेजें, साप्ताहिक भोजन योजना बनाएँ और खरीदारी सूची तैयार करें। रसोई का सामान सँभालें और सहेजी गई रेसिपी बिना इंटरनेट पढ़ें।',
  'अपनी रेसिपी, तस्वीरें और नोट एक जगह रखें। DishNest भोजन योजना, खरीदारी सूची और रसोई के सामान को व्यवस्थित करता है। रसोई का डेटा आपके डिवाइस पर रहता है।',
  'मुफ़्त संस्करण में अधिकतम 25 रेसिपी और एक भोजन योजना शामिल है। Premium में अधिक रेसिपी, इंपोर्ट, टेम्पलेट, अतिरिक्त योजनाएँ और संयुक्त खरीदारी सूची मिलती हैं। आजीवन पहुँच की एकमुश्त खरीद या मासिक या वार्षिक सदस्यता चुनें। पुष्टि से पहले Amazon पर कीमत और शर्तें देखें।',
  ['रेसिपी','व्यंजन','रेसिपी पुस्तक','भोजन योजना','खरीदारी सूची','रसोई','पैंट्री','कुकिंग टाइमर'],
  'सिस्टम का डार्क मोड, अधिक भाषा विकल्प और बड़े टेक्स्ट पर बेहतर कुकिंग नियंत्रण। आवाज़ पहचान उपलब्ध न होने पर स्पष्ट टच विकल्प।'),
 ('ja-JP','ja','ja','DishNest - レシピ帳・献立・買い物',
  'レシピを保存し、1週間の献立と買い物リストをまとめて管理。食材の在庫を把握して、保存したレシピをオフラインでも読めます。',
  'お気に入りのレシピ、写真、メモをひとつに。DishNestは献立、買い物リスト、食材の在庫をまとめるキッチンアプリです。キッチンのデータは端末内に保存されます。',
  '無料版では25件までのレシピと1つの献立表を利用できます。Premiumではレシピ件数の上限解除、取り込み、テンプレート、追加の献立表、複数の献立をまとめた買い物リストを利用できます。買い切りのライフタイムアクセス、月額、年額から選択。確定前にAmazonの価格と条件を確認してください。',
  ['レシピ帳','献立','買い物リスト','食材管理','料理','クッキングタイマー','レシピ保存','オフラインレシピ'],
  'システムのダークモード、言語の追加、大きな文字での調理操作を改善。音声認識が使えない場合のタッチ操作をわかりやすくしました。'),
 ('ko-KR','ko','ko','DishNest - 레시피북·식단·장보기',
  '레시피를 저장하고 일주일 식단과 장보기 목록을 정리하세요. 식료품 재고를 관리하고 저장한 레시피를 인터넷 없이 읽을 수 있습니다.',
  '레시피와 사진, 메모를 한곳에 모으세요. DishNest는 식단, 장보기 목록, 식료품 재고를 함께 관리하는 주방 앱입니다. 주방 데이터는 기기에 저장됩니다.',
  '무료 버전에는 최대 25개 레시피와 식단표 하나가 포함됩니다. Premium은 더 많은 레시피, 가져오기, 템플릿, 추가 식단표, 여러 식단의 통합 장보기 목록을 제공합니다. 평생 이용 일회성 구매 또는 월간·연간 구독 중 선택하세요. 구매 전 Amazon의 가격과 조건을 확인하세요.',
  ['레시피북','식단표','장보기 목록','식료품 관리','요리','주방 타이머','레시피 저장','오프라인 레시피'],
  '시스템 다크 모드, 추가 언어, 큰 글자에서의 요리 조작을 개선했습니다. 음성 인식을 사용할 수 없을 때 터치 대안을 명확히 안내합니다.'),
 ('zh-CN','zh-Hans','b+zh+Hans','DishNest - 食谱收藏与每周餐食计划',
  '收藏食谱、安排每周餐食、整理购物清单。管理家中食材库存，逐步烹饪，离线阅读已保存的食谱。',
  '将食谱、照片和笔记集中保存。DishNest把餐食计划、购物清单和食材库存放在一起，帮助你安排日常做饭。厨房数据保存在你的设备上。',
  '免费版包含最多25份食谱和一个餐食计划。Premium支持更多食谱、导入、模板、额外计划及合并多个计划的购物清单。可选择一次性购买终身使用权，或月度、年度订阅。确认购买前请查看Amazon显示的价格和条款。',
  ['食谱收藏','菜谱管理','每周菜单','购物清单','食材库存','做饭','厨房计时器','离线食谱'],
  '新增系统深色模式及更多语言选择，改善大字号下的烹饪操作，并在语音识别不可用时清楚提示触屏替代操作。'),
 ('zh-TW','zh-Hant','b+zh+Hant','DishNest - 食譜收藏與每週餐食計畫',
  '收藏食譜、安排每週餐食、整理購物清單。管理家中食材庫存，逐步烹飪，離線閱讀已儲存的食譜。',
  '集中儲存食譜、照片和筆記。DishNest將餐食計畫、購物清單和食材庫存放在一起，協助你安排日常下廚。廚房資料儲存在你的裝置上。',
  '免費版包含最多25份食譜和一個餐食計畫。Premium支援更多食譜、匯入、範本、額外計畫，以及合併多個計畫的購物清單。可選擇一次購買終身使用權，或月訂閱、年訂閱。確認購買前請查看Amazon顯示的價格與條款。',
  ['食譜收藏','食譜管理','每週菜單','購物清單','食材庫存','下廚','廚房計時器','離線食譜'],
  '新增系統深色模式與更多語言選擇，改善大字體下的烹飪操作，並在語音辨識無法使用時清楚提示觸控替代操作。'),
 ('tr-TR','tr','tr','DishNest - Tarif Defteri ve Yemek Planı',
  'Tariflerinizi kaydedin, haftalık yemeklerinizi ve alışverişinizi planlayın. Kiler stoklarını yönetin, kayıtlı tarifleri çevrimdışı okuyun.',
  'Tarifleriniz, fotoğraflarınız ve notlarınız bir arada. DishNest yemek planınızı, alışveriş listenizi ve kiler stoklarınızı düzenlemenize yardımcı olur. Mutfak verileri cihazınızda saklanır.',
  'Ücretsiz sürümde en fazla 25 tarif ve bir yemek planı bulunur. Premium daha fazla tarif, içe aktarma, şablonlar, ek planlar ve birleştirilmiş alışveriş listeleri sunar. Tek seferlik ömür boyu erişim satın alımını veya aylık ya da yıllık aboneliği seçin. Onaylamadan önce Amazon’daki fiyatı ve koşulları kontrol edin.',
  ['tarif defteri','yemek planı','haftalık menü','alışveriş listesi','kiler','yemek pişirme','mutfak zamanlayıcısı','çevrimdışı tarif'],
  'Sistem koyu modu, daha fazla dil ve büyük metinle daha iyi pişirme kontrolleri. Konuşma tanıma yoksa dokunmatik alternatif açıkça gösterilir.'),
 ('id-ID','id','in','DishNest - Buku Resep dan Rencana Menu',
  'Simpan resep, rencanakan menu mingguan, dan buat daftar belanja. Kelola persediaan dapur dan baca resep tersimpan tanpa internet.',
  'Resep, foto, dan catatan Anda dalam satu tempat. DishNest membantu mengatur rencana menu, daftar belanja, dan persediaan dapur. Data dapur disimpan di perangkat Anda.',
  'Versi gratis mencakup hingga 25 resep dan satu rencana menu. Premium menyediakan lebih banyak resep, impor, templat, rencana tambahan, dan daftar belanja gabungan. Pilih pembelian akses seumur hidup satu kali atau langganan bulanan atau tahunan. Periksa harga dan ketentuan Amazon sebelum mengonfirmasi.',
  ['buku resep','rencana menu','menu mingguan','daftar belanja','persediaan dapur','memasak','timer dapur','resep offline'],
  'Mode gelap sistem, pilihan bahasa tambahan, serta kontrol memasak yang lebih baik untuk teks besar. Alternatif sentuh diperjelas jika pengenalan suara tidak tersedia.'),
 ('sv-SE','sv','sv','DishNest - Receptbok och Matplanering',
  'Spara recept, planera veckans mat och skapa inköpslistor. Håll ordning i skafferiet och läs sparade recept utan internet.',
  'Dina recept, bilder och anteckningar på samma plats. DishNest hjälper dig med matplanering, inköpslistor och skafferiet. Köksuppgifterna sparas på din enhet.',
  'Gratisversionen innehåller upp till 25 recept och en matplan. Premium ger fler recept, import, mallar, extra planer och gemensamma inköpslistor. Välj ett engångsköp med livslång åtkomst eller en månads- eller årsprenumeration. Kontrollera pris och villkor hos Amazon innan du bekräftar.',
  ['receptbok','matplanering','veckomeny','inköpslista','skafferi','matlagning','kökstimer','recept offline'],
  'Systemets mörka läge, fler språk och bättre matlagningskontroller med stor text. Tydligare pekkontroller när taligenkänning saknas.'),
]

def text_resources(qualifier):
    return {n.get('name'):(n.text or '').replace("\\'", "'").replace('\\"','"').replace('\\n','\n')
            for n in ET.parse(ROOT/f'app/src/main/res/values-{qualifier}/strings.xml').getroot().findall('string')}

def draft(listing, previously_saved=False):
    historical_artwork = {row['locale'] for row in json.loads((ROOT/'marketing/amazon-artwork-uploads.json').read_text(encoding='utf-8'))['locales']}
    listing['updated_at']='2026-12-03'
    listing['status']='DRAFT - local production-copy update; native review and console synchronization pending'
    listing['draft_notes'].update(console_entered=False,console_verified_after_reload=False,
        previous_console_entry_retained=previously_saved,native_language_approved=False,localized_artwork_approved=False,
        localized_artwork_console_entered=False,localized_artwork_prepared=True,
        previous_artwork_console_entry_retained=listing['locale'] in historical_artwork,
        copy_scope='Local production-copy draft. No upload, submission or language approval inferred.',
        required_publisher_inputs=['Native language and legal/privacy approval', 'Verified data-preserving exact production APK hardware tests and signing-key recovery',
                                   'Remaining real Amazon purchase lifecycle evidence', 'Final live store forms, terms and publisher export certification'])
    return listing

def write(locale,listing):
    (ROOT/f'marketing/listing-{locale}.json').write_text(json.dumps(listing,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    base=json.loads((ROOT/'marketing/listing-en-GB.json').read_text(encoding='utf-8'))
    for locale in OLD:
        path=ROOT/f'marketing/listing-{locale}.json'
        listing=json.loads(path.read_text(encoding='utf-8'))
        parts=listing['full_description'].split('\n\n')
        listing['full_description']='\n\n'.join(parts[:-1]+[FOOTERS[locale]])
        listing['release_notes']=NOTES[locale]
        saved=listing['draft_notes'].get('console_entered',False) or listing['draft_notes'].get('previous_console_entry_retained',False)
        write(locale,draft(listing,saved))
    visuals=json.loads((ROOT/'marketing/visual-localization.json').read_text(encoding='utf-8'))
    for locale,visual,qualifier,title,short,intro,free,keywords,notes in NEW:
        listing=copy.deepcopy(base);listing.update(locale=locale,title=title,short_description=short,keywords=keywords,release_notes=notes)
        copy_data=visuals[visual];resources=text_resources(qualifier)
        paragraphs=[intro]+[head+'\n'+body for head,body in zip(copy_data['headlines'],copy_data['subheadlines'])]
        paragraphs += [resources['ui_no_registration_advertising_or_a_00a2f4'],free,resources['premium_terms']]
        listing['full_description']='\n\n'.join(paragraphs)
        listing['feature_bullets']=[copy_data['headlines'][i]+': '+copy_data['subheadlines'][i] for i in [0,1,2,5,3]]
        if locale == 'ja-JP':
            listing['title_pronunciation']='ディッシュネスト レシピチョウ コンダテ カイモノ'
        listing['draft_notes']['store_locale_availability_verified']=False
        listing['draft_notes']['keyword_basis']='Intent-based copy; search volume and ranking are not verified'
        write(locale,draft(listing))
    print('Prepared 19 localized production-copy drafts; no store contacted and no native approval inferred.')
