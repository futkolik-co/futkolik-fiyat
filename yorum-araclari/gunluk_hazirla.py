"""Kullanım: python3 -I gunluk_hazirla.py <newcards.json> <futkolik-yorumlar.json> <çıktı_klasörü>
Yorumu olmayan yeni promo/ikon/kahraman kartlarını bulur.
Çıktı: fk-veri.json (ChatGPT otomatiği için) ve kartlar.json (denetim için). Kart yoksa 'YENİ KART YOK' yazar."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import promo_cards, STILLER

yeni = json.load(open(sys.argv[1], encoding='utf-8')).get('rows', [])
yorum = json.load(open(sys.argv[2], encoding='utf-8'))
var = set(yorum['kartlar']) | set(yorum.get('esler', {}))
kartlar = [c for c in promo_cards(yeni, ozet_de=True) if c['id'] not in var]
os.makedirs(sys.argv[3], exist_ok=True)
if not kartlar:
    print('YENİ KART YOK')
    sys.exit(0)
talimat = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'talimat.txt'), encoding='utf-8').read()
json.dump({'talimat': talimat, 'stiller': STILLER, 'kartlar': kartlar},
          open(os.path.join(sys.argv[3], 'fk-veri.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(kartlar, open(os.path.join(sys.argv[3], 'kartlar.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'{len(kartlar)} yeni kart yorum bekliyor:')
print(', '.join(f"{c['ad']} {c['reyting']} {c['surum']}" for c in kartlar))
