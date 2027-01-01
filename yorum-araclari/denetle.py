"""Kullanım: python3 -I denetle.py <parti-kartlar.json> <gpt-cevabi.txt> [rows.json]
GPT'nin yazdığı yorumları kart verisiyle karşılaştırır. Hata varsa listeler, yoksa 'TEMİZ' der."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import ATTR, FACE, GKF, load_rows, STILLER

YASAK = ['fiyat', 'coin', 'piyasa', 'meta', 'en iyi kart', 'kesinlikle', 'efsane', 'tereyağı', 'uçuyor',
         'mutlaka al', '%', 'gerçek hayatta', 'kariyer']
STAT_ADLARI = sorted(set(ATTR + FACE + GKF), key=len, reverse=True)
ALANLAR = ['id', 'tip', 'ozet', 'guclu', 'zayif', 'en_iyi_mevki', 'rol']

cards = {c['id']: c for c in json.load(open(sys.argv[1], encoding='utf-8'))}
raw = open(sys.argv[2], encoding='utf-8').read().strip()
raw = re.sub(r'^```(?:json)?\s*|\s*```$', '', raw)
hatalar = []
try:
    out = json.loads(raw)
except Exception as e:
    sys.exit(f'JSON okunamadı: {e}')
if not isinstance(out, list):
    sys.exit('Çıktı bir JSON dizisi değil.')

# Tüm kartlardaki oyun stili adları (kartta olmayan stil anılmış mı diye)
TUM_STILLER = set()
kaynak = [r[14] for r in load_rows(sys.argv[3])] if len(sys.argv) > 3 else [', '.join(STILLER)]
for v in kaynak:
    for p in str(v or '').replace(';', ',').split(','):
        if p.strip():
            TUM_STILLER.add(p.strip().rstrip('+'))

goruldu = set()
for y in out:
    cid = str(y.get('id', ''))
    c = cards.get(cid)
    ad = c['ad'] if c else cid
    def hata(m): hatalar.append(f'{ad} ({cid}): {m}')
    if not c:
        hata('veride olmayan id'); continue
    if cid in goruldu:
        hata('aynı kart iki kez yazılmış')
    goruldu.add(cid)
    eksik = [a for a in ALANLAR if a not in y]
    if eksik:
        hata('eksik alan: ' + ', '.join(eksik)); continue
    if set(y) - set(ALANLAR):
        hata('fazla alan: ' + ', '.join(sorted(set(y) - set(ALANLAR))))
    if not (isinstance(y['guclu'], list) and len(y['guclu']) == 3):
        hata('guclu tam 3 madde olmalı')
    if not (isinstance(y['zayif'], list) and 1 <= len(y['zayif']) <= 2):
        hata('zayif 1-2 madde olmalı')
    mevkiler = [c['mevki']] + c['alt_mevkiler']
    if y['en_iyi_mevki'] not in mevkiler:
        hata(f"en_iyi_mevki '{y['en_iyi_mevki']}' kartta yok ({', '.join(mevkiler)})")
    if y['rol'] not in c['roller']:
        hata(f"rol '{y['rol']}' kartın rollerinde yok")
    elif not y['rol'].startswith(y['en_iyi_mevki'] + ' '):
        hata(f"rol '{y['rol']}' seçilen mevkiyle ({y['en_iyi_mevki']}) uyuşmuyor")

    metinler = [y['tip'], y['ozet']] + list(y['guclu']) + list(y['zayif'])
    tum = ' '.join(str(m) for m in metinler)
    low = tum.lower()
    for w in YASAK:
        if w in low:
            hata(f"yasak ifade: '{w}'")
    if len(re.findall(r'[.!?](\s|$)', str(y['ozet']).strip() + ' ')) > 2:
        hata('ozet 2 cümleden uzun')
    for m in list(y['guclu']) + list(y['zayif']):
        if len(str(m).split()) > 12:
            hata(f"madde 12 kelimeden uzun: '{m}'")

    SAYI = {'bir': 1, 'iki': 2, 'üç': 3, 'dört': 4, 'beş': 5}
    for m in re.finditer(r'(bir|iki|üç|dört|beş|[1-5])\s*yıldız(?:lı)?\s*(yetenek(?:\s+ve\s+zayıf\s+ayak)?|zayıf\s+ayak)?', low):
        n = SAYI.get(m.group(1)) or int(m.group(1)); ne = m.group(2) or ''
        if ne.startswith('yetenek') and c['yetenek_yildiz'] != n: hata(f"yetenek {c['yetenek_yildiz']} yıldız, '{m.group(0).strip()}' yazılmış")
        if 'zayıf' in ne and c['zayif_ayak'] != n: hata(f"zayıf ayak {c['zayif_ayak']} yıldız, '{m.group(0).strip()}' yazılmış")
        if not ne and n not in (c['yetenek_yildiz'], c['zayif_ayak']): hata(f"'{m.group(0).strip()}' kartın yıldızlarıyla uyuşmuyor")

    for m in re.finditer(r'(bir|iki|üç|dört|beş|[1-5])\s*yıldız(?:lı)?\s*(yetene|zayıf\s+aya)', low):
        n = SAYI.get(m.group(1)) or int(m.group(1)); gercek = c['yetenek_yildiz'] if m.group(2) == 'yetene' else c['zayif_ayak']
        if n != gercek: hata(f"'{m.group(0)}' yazılmış, gerçek {gercek}")
    for m in re.finditer(r'(yetenek|zayıf ayak)(?:ı|i)?\s*:?\s*(bir|iki|üç|dört|beş|[1-5])\s*yıldız', low):
        n = SAYI.get(m.group(2)) or int(m.group(2)); gercek = c['yetenek_yildiz'] if m.group(1) == 'yetenek' else c['zayif_ayak']
        if n != gercek: hata(f"'{m.group(0)}' yazılmış, gerçek {gercek}")

    # Rakamlar kartın verisinde var mı
    degerler = set(c['ana_statlar'].values()) | set(c['detay_statlar'].values()) | {
        c['reyting'], c['yetenek_yildiz'], c['zayif_ayak']}
    if c['boy_cm']:
        degerler.add(c['boy_cm'])
    for n in re.findall(r'\d+', tum):
        if int(n) not in degerler:
            hata(f"'{n}' rakamı kart verisinde yok")

    # Oyun stilleri: kartta olmayan stil anılmış mı
    kart_stil = {p.rstrip('+') for p in c['oyun_stilleri']}
    for s in TUM_STILLER - kart_stil:
        if re.search(r'\b' + re.escape(s) + r'\b', tum, re.I):
            hata(f"kartta olmayan oyun stili: '{s}'")
    for p in c['oyun_stilleri']:
        if p.endswith('+') and re.search(r'\b' + re.escape(p.rstrip('+')) + r'\b(?!\+)', tum) and p not in tum:
            pass  # plus'sız anılması serbest
    for p in re.findall(r'([A-Z][A-Za-z ]+?)\+', tum):
        if p.strip() in kart_stil and p.strip() + '+' not in c['oyun_stilleri']:
            hata(f"'{p.strip()}+' kartta + seviyesinde değil")

    # Uydurma İngilizce terim (var olmayan oyun stili/rol) var mı
    rol_adlari = {re.sub(r'^[A-Z]{2,3} |\+*$', '', x) for x in c['roller']}
    izinli = TUM_STILLER | rol_adlari | set(c['ad'].split())
    for m in (x for metin in metinler for x in re.finditer(r"\b([A-Z][a-z0-9']+(?: [A-Z][a-z0-9']+)+|[A-Z][a-z]+)(\+*)", str(metin))):
        terim, arti = m.group(1), m.group(2)
        if (' ' in terim or arti) and terim not in izinli and not set(terim.split()) <= izinli:
            hata(f"bilinmeyen İngilizce terim: '{terim}{arti}'")

    # Detay statı olmayan kartta detay stat iddiası
    if not c['detay_statlar']:
        for s_ in set(ATTR) - set(FACE):
            if re.search(r'(?<!\w)' + re.escape(s_) + r'(?!\w)', tum, re.I):
                hata(f"kartın detay statı yok ama '{s_}' yazılmış")

    # Güçlü/zayıf yönler statlarla tutarlı mı
    statlar = {**c['ana_statlar'], **c['detay_statlar']}
    def anilan(m):
        t, bul = str(m), []
        for s in STAT_ADLARI:
            pat = r'(?<!\w)' + re.escape(s) + r'(?!\w)'
            if s in statlar and re.search(pat, t, re.I):
                bul.append(s); t = re.sub(pat, '', t, flags=re.I)
        return bul
    for m in y['guclu']:
        for s in anilan(m):
            if statlar[s] < 80:
                hata(f"güçlü yön '{s}' ama değeri {statlar[s]}")
    HUCUM = {'ST', 'CF', 'LW', 'RW', 'CAM', 'LM', 'RM'}
    SAVUNMA_STAT = {'Top kesme', 'Savunma farkındalığı', 'Ayakta müdahale', 'Kayarak müdahale', 'Defans'}
    BEK_STOPER = {'CB', 'LB', 'RB', 'LWB', 'RWB', 'CDM'}
    HUCUM_STAT = {'Bitiricilik', 'Vole', 'Penaltı', 'Frikik', 'Falso', 'Uzaktan şut', 'Hücum pozisyonu', 'Şut', 'Şut gücü'}
    for m in y['zayif']:
        for s in anilan(m):
            if statlar[s] >= 80:
                hata(f"zayıf yön '{s}' ama değeri {statlar[s]}")
            if y['en_iyi_mevki'] in HUCUM and s in SAVUNMA_STAT:
                hata(f"zayıf yön '{s}' {y['en_iyi_mevki']} mevkisi için önemsiz")
            if y['en_iyi_mevki'] in BEK_STOPER and s in HUCUM_STAT:
                hata(f"zayıf yön '{s}' {y['en_iyi_mevki']} mevkisi için önemsiz")

for cid, c in cards.items():
    if cid not in goruldu:
        hatalar.append(f"{c['ad']} ({cid}): GPT bu kartı atlamış")

if hatalar:
    print(f'{len(hatalar)} SORUN:')
    print('\n'.join('- ' + h for h in hatalar))
    sys.exit(1)
print(f'TEMİZ: {len(out)} kartın hepsi kontrolden geçti.')
