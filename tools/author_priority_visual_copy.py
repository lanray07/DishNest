"""Authored localized store copy and isolated demo records. No network or app data.

These drafts require native review. Quantities and SI codes remain structured;
ingredient names, instructions and headlines are localized rather than overlaid
on an English application screen.
"""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
data={}
def add(locale,heads,subs,footer,sample):
    data[locale]={'native_language_approved':False,'headlines':heads.split('|'),'subheadlines':subs.split('|'),
                  'footer':footer,'sample':dict(zip(['title','description','ingredients','steps','pastaTitle',
                    'pastaIngredients','pastaSteps','collection','easy','category'],sample))}
    assert len(data[locale]['headlines'])==len(data[locale]['subheadlines'])==8

add('ja',
 '自分だけのレシピ帳|1週間の献立をまとめて|買い物リストを自動作成|手順を見ながら料理|取り込み前に確認|食材の在庫を把握|保存したレシピはオフラインでも|毎日の食事をもっと気軽に',
 'レシピ、写真、メモをひとつに。|人数に合わせて分量を調整し、献立を整理。|食材をまとめ、在庫の分量を差し引きます。|タッチ操作、読み上げ、複数のタイマーに対応。|取り込みはPremium機能。写真の文字認識は英語のみ対応。|分量と確認日を記録。リマインダーは任意で設定。|保存したレシピはインターネットなしで読めます。|献立テンプレートと追加の献立表にはPremiumが必要です。',
 'サンプルレシピ · 音声機能の対応状況は端末により異なります',
 ['レモンとハーブのチキン','レモンが香る、鶏肉と野菜の一皿。',
  ['300 g 鶏肉','200 g ひよこ豆','150 g トマト','1 レモン','15 ml オリーブオイル','1 ズッキーニ'],
  ['オーブンを200°Cに予熱します。ズッキーニとトマトを切ります。','耐熱皿に野菜、ひよこ豆、鶏肉を入れ、オイルとレモンを加えます。','鶏肉の中まで火が通るまで焼きます。最も厚い部分を食品用温度計で確認します。'],
  'トマトのパスタ',['400 g パスタ','600 g トマト','2 にんにくのかけら','30 ml オリーブオイル'],
  ['トマトとにんにくをオリーブオイルで柔らかくなるまで煮ます。','袋の表示に従ってパスタをゆで、湯を切ってソースと合わせます。'],
  '日々の定番','簡単','材料'])

add('ko',
 '나만의 레시피북|일주일 식단을 한눈에|식단에서 장보기 목록으로|한 단계씩 따라 요리하기|가져오기 전에 확인|식료품 재고 관리|저장한 레시피를 오프라인으로|매일의 식사를 더 간편하게',
 '레시피와 사진, 메모를 한곳에 모으세요.|인원에 맞춰 분량을 조절하고 식단을 정리하세요.|재료를 합산하고 보유한 양을 차감합니다.|터치 조작, 음성 읽기, 여러 타이머를 지원합니다.|가져오기는 Premium 기능입니다. 사진의 글자 인식은 영어만 지원합니다.|수량과 확인 날짜를 기록하고 알림은 선택해서 설정하세요.|저장한 레시피는 인터넷 없이도 읽을 수 있습니다.|식단 템플릿과 추가 식단표는 Premium이 필요합니다.',
 '예시 레시피 · 음성 기능 지원은 기기에 따라 다릅니다',
 ['레몬 허브 치킨','레몬 향이 어우러진 닭고기와 채소 요리입니다.',
  ['300 g 닭고기','200 g 병아리콩','150 g 토마토','1 레몬','15 ml 올리브유','1 주키니'],
  ['오븐을 200°C로 예열하고 주키니와 토마토를 썹니다.','오븐용 그릇에 채소, 병아리콩, 닭고기를 담고 올리브유와 레몬을 넣습니다.','닭고기 속까지 완전히 익힙니다. 가장 두꺼운 부분을 식품용 온도계로 확인하세요.'],
  '토마토 파스타',['400 g 파스타','600 g 토마토','2 마늘 쪽','30 ml 올리브유'],
  ['토마토와 마늘을 올리브유에 넣고 부드러워질 때까지 끓입니다.','포장지의 안내에 따라 파스타를 삶고 물을 뺀 뒤 소스와 섞습니다.'],
  '매일 즐기는 요리','쉬움','재료'])

add('zh-Hans',
 '专属食谱收藏|轻松安排一周餐食|按餐食计划生成购物清单|逐步跟随烹饪|导入前先检查|掌握家中食材库存|离线查看已保存食谱|让日常做饭更从容',
 '食谱、照片和笔记，集中保存。|按人数调整份量，安排一周餐食。|合并所需食材，并扣除家中已有数量。|支持触屏操作、语音朗读和多个计时器。|导入属于Premium功能；照片文字识别仅支持英语。|记录数量和检查日期，可自行开启提醒。|已保存的食谱无需联网即可阅读。|餐食模板和额外餐食计划需要Premium。',
 '示例食谱 · 语音功能支持情况因设备而异',
 ['柠檬香草鸡肉','柠檬清香搭配鸡肉与蔬菜。',
  ['300 g 鸡肉','200 g 鹰嘴豆','150 g 番茄','1 柠檬','15 ml 橄榄油','1 西葫芦'],
  ['烤箱预热至200°C，将西葫芦和番茄切片。','将蔬菜、鹰嘴豆和鸡肉放入烤盘，加入橄榄油和柠檬。','烤至鸡肉内部完全熟透，用食品温度计检查最厚的部位。'],
  '番茄意面',['400 g 意面','600 g 番茄','2 蒜瓣','30 ml 橄榄油'],
  ['用橄榄油煮番茄和大蒜，直到变软。','按包装说明煮好意面，沥水后拌入酱汁。'],
  '日常拿手菜','简单','食材'])

add('zh-Hant',
 '專屬食譜收藏|輕鬆安排一週餐食|依餐食計畫產生購物清單|逐步跟著烹飪|匯入前先檢查|掌握家中食材庫存|離線查看已儲存食譜|讓日常下廚更從容',
 '集中儲存食譜、照片和筆記。|依人數調整份量，安排一週餐食。|合併所需食材，並扣除家中已有的數量。|支援觸控操作、語音朗讀和多個計時器。|匯入屬於Premium功能；照片文字辨識僅支援英語。|記錄數量和檢查日期，可自行開啟提醒。|已儲存的食譜不需連網即可閱讀。|餐食範本和額外餐食計畫需要Premium。',
 '示範食譜 · 語音功能支援情況依裝置而異',
 ['檸檬香草雞肉','檸檬清香搭配雞肉與蔬菜。',
  ['300 g 雞肉','200 g 鷹嘴豆','150 g 番茄','1 檸檬','15 ml 橄欖油','1 櫛瓜'],
  ['烤箱預熱至200°C，將櫛瓜和番茄切片。','將蔬菜、鷹嘴豆和雞肉放入烤盤，加入橄欖油和檸檬。','烤至雞肉內部完全熟透，使用食品溫度計檢查最厚的部位。'],
  '番茄義大利麵',['400 g 義大利麵','600 g 番茄','2 蒜瓣','30 ml 橄欖油'],
  ['用橄欖油煮番茄和大蒜，直到變軟。','依包裝說明煮好義大利麵，瀝水後拌入醬汁。'],
  '日常拿手菜','簡單','食材'])

add('tr',
 'Kendi tarif defteriniz|Haftalık yemeklerinizi planlayın|Planınızdan alışveriş listesine|Adım adım yemek pişirin|İçe aktarmadan önce inceleyin|Kiler stoklarınızı takip edin|Kayıtlı tariflerinize çevrimdışı erişin|Günlük yemekleri kolaylaştırın',
 'Tarifler, fotoğraflar ve notlar bir arada.|Porsiyonları ayarlayın, haftanızı düzenleyin.|Malzemeleri birleştirin, kilerdeki miktarları düşün.|Dokunmatik kontroller, sesli okuma ve birden fazla zamanlayıcı.|İçe aktarma Premium özelliğidir. Fotoğraftan metin tanıma yalnızca İngilizceyi destekler.|Miktarları ve kontrol tarihlerini kaydedin; hatırlatıcılar isteğe bağlıdır.|Kaydedilmiş tarifleri internet bağlantısı olmadan okuyun.|Yemek planı şablonları ve ek planlar Premium gerektirir.',
 'Örnek tarifler · Sesli özelliklerin desteği cihaza göre değişir',
 ['Limonlu ve otlu tavuk','Limon aromalı tavuk ve sebzeler.',
  ['300 g tavuk','200 g nohut','150 g domates','1 limon','15 ml zeytinyağı','1 kabak'],
  ['Fırını 200°C’ye ısıtın. Kabağı ve domatesleri dilimleyin.','Sebzeleri, nohudu ve tavuğu fırın kabına koyun. Yağı ve limonu ekleyin.','Tavuğun içi tamamen pişene kadar fırında tutun. En kalın kısmını gıda termometresiyle kontrol edin.'],
  'Domatesli makarna',['400 g makarna','600 g domates','2 sarımsak dişi','30 ml zeytinyağı'],
  ['Domatesleri ve sarımsağı zeytinyağında yumuşayana kadar pişirin.','Makarnayı paketindeki talimata göre haşlayın, süzün ve sosla karıştırın.'],
  'Günlük favoriler','Kolay','Malzemeler'])

add('id',
 'Buku resep pribadi Anda|Rencanakan menu seminggu|Daftar belanja dari rencana menu|Masak langkah demi langkah|Tinjau sebelum mengimpor|Pantau persediaan dapur|Buka resep tersimpan saat offline|Memasak sehari-hari jadi mudah',
 'Resep, foto, dan catatan dalam satu tempat.|Sesuaikan porsi dan atur menu mingguan.|Gabungkan bahan dan kurangi dengan stok yang tersedia.|Kontrol sentuh, pembacaan suara, dan beberapa timer.|Impor memerlukan Premium. Pengenalan teks foto hanya mendukung bahasa Inggris.|Catat jumlah dan tanggal pemeriksaan; pengingat bersifat opsional.|Baca resep yang telah disimpan tanpa koneksi internet.|Templat menu dan rencana menu tambahan memerlukan Premium.',
 'Resep contoh · Dukungan suara bergantung pada perangkat',
 ['Ayam lemon dan herba','Ayam dan sayuran dengan aroma lemon segar.',
  ['300 g daging ayam','200 g kacang arab','150 g tomat','1 lemon','15 ml minyak zaitun','1 zukini'],
  ['Panaskan oven hingga 200°C. Iris zukini dan tomat.','Masukkan sayuran, kacang arab, dan ayam ke loyang. Tambahkan minyak dan lemon.','Panggang hingga bagian dalam ayam matang sepenuhnya. Periksa bagian paling tebal dengan termometer makanan.'],
  'Pasta tomat',['400 g pasta','600 g tomat','2 siung bawang putih','30 ml minyak zaitun'],
  ['Masak tomat dan bawang putih dengan minyak zaitun hingga lunak.','Rebus pasta sesuai petunjuk kemasan, tiriskan, lalu campurkan dengan saus.'],
  'Favorit sehari-hari','Mudah','Bahan'])

add('sv',
 'Din personliga receptbok|Planera veckans måltider|Inköpslistan börjar med matplanen|Laga mat steg för steg|Granska innan du importerar|Håll koll på skafferiet|Läs sparade recept utan internet|Gör vardagsmaten enklare',
 'Recept, bilder och anteckningar på samma plats.|Anpassa portionerna och planera veckan.|Slå ihop ingredienser och dra av det som finns hemma.|Pekkontroller, uppläsning och flera timerfunktioner.|Import kräver Premium. Textigenkänning i bilder stöder endast engelska.|Spara mängder och kontrolldatum. Påminnelser är valfria.|Läs redan sparade recept utan internetanslutning.|Mallar och extra matplaner kräver Premium.',
 'Exempelrecept · Röststödet varierar mellan enheter',
 ['Citron- och örtkyckling','Kyckling och grönsaker med frisk citron.',
  ['300 g kyckling','200 g kikärtor','150 g tomater','1 citron','15 ml olivolja','1 zucchini'],
  ['Värm ugnen till 200°C. Skiva zucchinin och tomaterna.','Lägg grönsaker, kikärtor och kyckling i en ugnsform. Tillsätt olja och citron.','Tillaga tills kycklingen är helt genomstekt. Kontrollera den tjockaste delen med en mattermometer.'],
  'Tomatpasta',['400 g pasta','600 g tomater','2 vitlöksklyftor','30 ml olivolja'],
  ['Låt tomater och vitlök sjuda i olivolja tills de är mjuka.','Koka pastan enligt förpackningen, häll av vattnet och blanda med såsen.'],
  'Vardagsfavoriter','Enkel','Ingredienser'])

if __name__=='__main__':
    (ROOT/'marketing/priority-visual-copy.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Prepared seven authored visual-copy drafts with structured localized sample records; native approval pending.')
