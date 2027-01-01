"""Futkolik yorum hattı — ortak veri okuma (sitenin katalog satır düzeni)."""
import json

FACE = ['Hız', 'Şut', 'Pas', 'Dripling', 'Defans', 'Fizik']
GKF = ['Uçma', 'Top tutma', 'Ayakla oyun', 'Refleks', 'Hız', 'Pozisyon alma']
ATTR = ['Hızlanma', 'Sprint hızı', 'Hücum pozisyonu', 'Bitiricilik', 'Şut gücü', 'Uzaktan şut', 'Vole',
        'Penaltı', 'Görüş', 'Orta', 'Frikik', 'Kısa pas', 'Uzun pas', 'Falso', 'Çeviklik', 'Denge',
        'Reaksiyon', 'Top kontrolü', 'Dripling', 'Soğukkanlılık', 'Top kesme', 'Kafa vuruşu',
        'Savunma farkındalığı', 'Ayakta müdahale', 'Kayarak müdahale', 'Sıçrama', 'Dayanıklılık', 'Güç',
        'Agresiflik', 'Uçma', 'Top tutma', 'Ayakla oyun', 'Refleks', 'Pozisyon alma']
PROMO_TYPES = {'promo', 'icon', 'hero'}
STILLER = ['1v1 Close Down', 'Acrobatic', 'Aerial Fortress', 'Anticipate', 'Block', 'Bruiser', 'Chip Shot', 'Cross Claimer',
           'Dead Ball', 'Deflector', 'Enforcer', 'Far Reach', 'Far Throw', 'Finesse Shot', 'First Touch', 'Footwork',
           'Gamechanger', 'Incisive Pass', 'Intercept', 'Inventive', 'Jockey', 'Long Ball Pass', 'Long Throw',
           'Low Driven Shot', 'Pinged Pass', 'Power Shot', 'Precision Header', 'Press Proven', 'Quick Step', 'Rapid',
           'Relentless', 'Rush Out', 'Slide Tackle', 'Technical', 'Tiki Taka', 'Trickster', 'Whipped Pass']


def decode(s, keys):
    out = {}
    for i, k in enumerate(keys):
        p = s[i * 2:i * 2 + 2] if isinstance(s, str) else ''
        if p.isdigit() and int(p) >= 1:
            out[k] = int(p)
    return out


def load_rows(path):
    d = json.load(open(path, encoding='utf-8'))
    return d['base'] + d['delta']


def card(r):
    """Satırı GPT'ye gidecek sade kart nesnesine çevirir."""
    gk = r[4] == 'GK'
    face = decode(r[7], GKF if gk else FACE)
    detail = decode(r[8], ATTR) if len(r) > 20 and r[20] == 'detail' else {}
    if not gk:
        for k in ['Uçma', 'Top tutma', 'Ayakla oyun', 'Refleks', 'Pozisyon alma']:
            detail.pop(k, None)
    ps = [x.strip() for x in str(r[14] or '').replace(';', ',').split(',') if x.strip()]
    roles = [x.strip() for x in str(r[15] or '').split(',') if x.strip()]
    return {
        'id': str(r[17]),
        'ad': r[0],
        'surum': str(r[2]).split(' · ')[0],
        'reyting': r[3],
        'mevki': r[4],
        'alt_mevkiler': list(r[5] or []),
        'yetenek_yildiz': r[9],
        'zayif_ayak': r[10],
        'ayak': {'right': 'sağ', 'left': 'sol'}.get(r[11], r[11]),
        'boy_cm': r[12] or None,
        'ana_statlar': face,
        'detay_statlar': detail,
        'oyun_stilleri': ps,
        'roller': roles,
        'hizlanma_tipi': (r[23] or {}).get('accelerate_type') if len(r) > 23 and isinstance(r[23], dict) else None,
    }


def promo_cards(rows, ozet_de=False):
    """Promo/ikon/kahraman kartları; holografik kopyalar elenir. ozet_de=True ise detaysız (summary) satırlar da alınır."""
    seen, out = set(), []
    for r in rows:
        if len(r) < 23 or r[22] not in PROMO_TYPES or 'Holografik' in str(r[2]):
            continue
        if (r[20] != 'detail' and not (ozet_de and r[20] == 'summary')) or str(r[17]) in seen:
            continue
        seen.add(str(r[17]))
        out.append(card(r))
    out.sort(key=lambda c: (-c['reyting'], c['ad']))
    return out
