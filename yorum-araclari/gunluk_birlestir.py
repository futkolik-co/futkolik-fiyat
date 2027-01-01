"""Kullanım: python3 -I gunluk_birlestir.py <kartlar.json> <gelen-yorumlar.json> <futkolik-yorumlar.json> <çıktı.json>
gelen-yorumlar.json: {id: {tip, ozet, guclu, zayif, en_iyi_mevki, rol}} veya [{id, ...}] (GPT ya da Claude yazmış olabilir).
Her yorumu biçim kalıbına çevirir, denetle.py kurallarıyla denetler; sadece TEMİZ olanları ekler.
Geçemeyenleri ve hiç yorumu olmayan kartları listeler."""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from normallestir import yorum as normal

kartlar = {c['id']: c for c in json.load(open(sys.argv[1], encoding='utf-8'))}
gelen = json.load(open(sys.argv[2], encoding='utf-8'))
if isinstance(gelen, list):
    gelen = {str(g['id']): g for g in gelen}
ana = json.load(open(sys.argv[3], encoding='utf-8'))
ALAN = ['tip', 'ozet', 'guclu', 'zayif', 'en_iyi_mevki', 'rol']
denetci = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'denetle.py')
eklendi, red = [], []
for cid, c in kartlar.items():
    y = gelen.get(cid)
    if not y:
        red.append((c['ad'], ['yorum yok']))
        continue
    try:
        y = normal({a: y[a] for a in ALAN}, c)
    except Exception as e:
        red.append((c['ad'], [f'bozuk: {e}']))
        continue
    with tempfile.TemporaryDirectory() as d:
        kf, yf = os.path.join(d, 'k.json'), os.path.join(d, 'y.json')
        json.dump([c], open(kf, 'w', encoding='utf-8'), ensure_ascii=False)
        json.dump([{'id': cid, **y}], open(yf, 'w', encoding='utf-8'), ensure_ascii=False)
        p = subprocess.run([sys.executable, '-I', denetci, kf, yf], capture_output=True, text=True)
    if p.returncode == 0:
        ana['kartlar'][cid] = y
        eklendi.append(c['ad'])
    else:
        red.append((c['ad'], [l[2:] for l in p.stdout.splitlines() if l.startswith('- ')]))
ana['adet'] = len(ana['kartlar'])
json.dump(ana, open(sys.argv[4], 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'EKLENDİ {len(eklendi)}: ' + ', '.join(eklendi))
print(f'GEÇEMEDİ {len(red)}')
for ad, h in red:
    print(f'- {ad}: ' + '; '.join(h))
print(f"Toplam yorumlu kart: {ana['adet']}")
