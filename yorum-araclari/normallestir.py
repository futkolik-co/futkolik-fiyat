"""Güçlü/zayıf maddelerini tek kalıba çevirir (sitedeki 1.305 yorumla aynı kurallar).
Kalıplar: "Stat 98", "Stat 98 · Açıklama", "Zayıf ayak 3 yıldız", "Yetenek 4 yıldız · Açıklama",
"Boy 192 cm", "Oyun stili: Tiki Taka+", "Mevkisi için belirgin bir zayıflığı yok"."""
import re
from ortak import STILLER

SAYI = {'bir': 1, 'iki': 2, 'üç': 3, 'dört': 4, 'beş': 5}
YOK = 'Mevkisi için belirgin bir zayıflığı yok'


def tr_lower(s):
    return s.replace('I', 'ı').replace('İ', 'i').lower()


def cap(d):
    d = d.strip()
    if not d:
        return d
    f = d[0]
    f = 'İ' if f == 'i' else 'I' if f == 'ı' else f.upper()
    return f + d[1:]


def madde(b, c):
    s = str(b).strip().rstrip('.')
    st = {**c['ana_statlar'], **c['detay_statlar']}

    def ad(x):
        x = tr_lower(x.strip())
        for a in st:
            if tr_lower(a) == x:
                return a
        return None

    if re.search(r'belirgin|zayıflı|düşük stat bulunmuyor', s, re.I) and not re.search(r'\d', s):
        return YOK
    m = re.match(r'^(\d+)\s+([^\d,:]+?)$', s)
    if m and ad(m.group(2)) and st[ad(m.group(2))] == int(m.group(1)):
        return f'{ad(m.group(2))} {m.group(1)}'
    m = re.match(r'^(\d+)\s+(.+?) ve (.+)$', s)
    if m:
        return f'{m.group(2)} ve {m.group(3)} {m.group(1)}'
    m = re.match(r'^([^\d,:;·]+?):?\s+(\d+)\s*(?:,|;|:|\s+ile\s+|\s+·\s+)\s*(.+)$', s)
    if m and ad(m.group(1)) and st[ad(m.group(1))] == int(m.group(2)):
        return f'{ad(m.group(1))} {m.group(2)} · {cap(m.group(3))}'
    m = re.match(r'^([^\d,:]+?):?\s+(\d+)$', s)
    if m and ad(m.group(1)) and st[ad(m.group(1))] == int(m.group(2)):
        return f'{ad(m.group(1))} {m.group(2)}'
    low = tr_lower(s)
    k = n = None
    m = re.match(r'^(zayıf ayak|yetenek)(?:\s*yıldızı)?\s*:?\s*(bir|iki|üç|dört|beş|[1-5])\s*yıldız(?:lı)?\s*[,:]?\s*(.*)$', low)
    if m:
        k, n, rest = m.group(1), SAYI.get(m.group(2)) or int(m.group(2)), m.group(3)
    else:
        m = re.match(r'^(bir|iki|üç|dört|beş|[1-5])\s*yıldız(?:lı)?\s*(zayıf ayak|yetenek)\s*[,:]?\s*(.*)$', low)
        if m:
            k, n, rest = m.group(2), SAYI.get(m.group(1)) or int(m.group(1)), m.group(3)
    if k:
        gercek = c['yetenek_yildiz'] if k == 'yetenek' else c['zayif_ayak']
        if gercek == n:
            r = s[len(s) - len(rest):].strip() if rest else ''
            return ('Yetenek' if k == 'yetenek' else 'Zayıf ayak') + f' {n} yıldız' + (f' · {cap(r)}' if r else '')
    m = re.match(r'^(\d{3}) cm boy[,;]?\s*(.*)$', s)
    if m:
        return f'Boy {m.group(1)} cm' + (f' · {cap(m.group(2))}' if m.group(2) else '')
    m = re.match(r'^(.+?)(\+?)\s*oyun stili$', s)
    if m:
        return f'Oyun stili: {m.group(1).strip()}{m.group(2)}'
    if s.rstrip('+') in STILLER:
        return f'Oyun stili: {s}'
    return s


def yorum(y, c):
    y = dict(y)
    y['ozet'] = re.sub(r'(\w+) istatistiği', r'\1 değeri', str(y['ozet']).strip()).replace('istatistiksel ', '')
    y['guclu'] = [madde(b, c) for b in y['guclu']]
    y['zayif'] = [madde(b, c) for b in y['zayif']]
    return y
