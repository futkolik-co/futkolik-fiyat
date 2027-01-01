"""FUTKOLİK kimya ek verisi — günlük tamamlama.
Kullanım: python3 -I kimya_gunluk.py futkolik-kimya.json newcards.json dfx1.json [dfx2.json ...]
dfx*.json: datafluxor_catalog_page çıktıları (updated_since = son 2 gün, limit 1000).
newcards.json'daki yeni kartlardan ayrıntılı statı / koşu tarzı / cinsiyeti eksik olanları
DataFluxor verisiyle futkolik-kimya.json içindeki "ek" alanına yazar. Veri uydurmaz:
DataFluxor'da bulunmayan kart atlanır ve raporda listelenir.
"""
import json, sys
ATTR = ['Hızlanma','Sprint hızı','Hücum pozisyonu','Bitiricilik','Şut gücü','Uzaktan şut','Vole','Penaltı','Görüş','Orta','Frikik','Kısa pas','Uzun pas','Falso','Çeviklik','Denge','Reaksiyon','Top kontrolü','Dripling','Soğukkanlılık','Top kesme','Kafa vuruşu','Savunma farkındalığı','Ayakta müdahale','Kayarak müdahale','Sıçrama','Dayanıklılık','Güç','Agresiflik','Uçma','Top tutma','Ayakla oyun','Refleks','Pozisyon alma']
MAP = {'acceleration':'Hızlanma','sprint_speed':'Sprint hızı','positioning':'Hücum pozisyonu','finishing':'Bitiricilik','shot_power':'Şut gücü','long_shots':'Uzaktan şut','volleys':'Vole','penalties':'Penaltı','vision':'Görüş','crossing':'Orta','fk_accuracy':'Frikik','short_passing':'Kısa pas','long_passing':'Uzun pas','curve':'Falso','agility':'Çeviklik','balance':'Denge','reactions':'Reaksiyon','ball_control':'Top kontrolü','dribbling':'Dripling','composure':'Soğukkanlılık','interceptions':'Top kesme','heading_accuracy':'Kafa vuruşu','defensive_awareness':'Savunma farkındalığı','standing_tackle':'Ayakta müdahale','sliding_tackle':'Kayarak müdahale','jumping':'Sıçrama','stamina':'Dayanıklılık','strength':'Güç','aggression':'Agresiflik','gk_diving':'Uçma','gk_handling':'Top tutma','gk_kicking':'Ayakla oyun','gk_reflexes':'Refleks','gk_positioning':'Pozisyon alma'}
KS = {'EXPLOSIVE':'E','LENGTHY':'L','CONTROLLED':'C'}
KLIG = {'3F Superliga','Arkema Première Ligue','Barclays WSL','Calcio A Femminile','Ceska Liga Žen','GPFBL','Liga F','Liga Portugal Feminino','NWSL','Nederland Vrouwen Liga','Norge Kvinner Liga','Schweizer Damen Liga',"Scottish Women's League",'Sverige Liga','Ísland Kvennadeild'}

def main():
    kp, np = sys.argv[1], sys.argv[2]
    K = json.load(open(kp, encoding='utf-8'))
    ek = K.setdefault('ek', {}); kad = set(map(str, K.get('kadin', [])))
    rows = [r for r in json.load(open(np, encoding='utf-8')).get('rows', []) if isinstance(r, list) and len(r) > 17]
    dfx = {}
    for f in sys.argv[3:]:
        d = json.load(open(f, encoding='utf-8')); d = d.get('data', d)
        for c in d.get('cards', []): dfx[str(c['ea_id'])] = c
    eklenen, bulunamayan = 0, []
    for r in rows:
        i = str(r[17]); e = dict(ek.get(i, {}))
        meta = r[23] if len(r) > 23 and isinstance(r[23], dict) else {}
        detay = bool(r[8]) and len(str(r[8])) >= 58
        if detay and meta.get('accelerate_type') and (i in kad or "(Women's)" not in str(r[6])):
            continue
        if "(Women's)" in str(r[6]) and i not in kad: e['w'] = 1
        c = dfx.get(i)
        if c:
            det = c.get('details') or {}
            if not meta.get('accelerate_type') and det.get('accelerate_type') in KS: e['k'] = KS[det['accelerate_type']]
            ds = det.get('detailed_stats') or {}
            if not detay and ds:
                m = {MAP[k]: v for k, v in ds.items() if k in MAP and isinstance(v, int)}
                e['d'] = ''.join(f"{m[a]:02d}" if a in m else '--' for a in ATTR)
            if c.get('league') in KLIG and i not in kad: e['w'] = 1
        elif not detay:
            bulunamayan.append(f"{i} {r[0]} {r[3]}")
        if e and e != ek.get(i): ek[i] = e; eklenen += 1
    json.dump(K, open(kp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f"yeni kart: {len(rows)} · ek güncellenen: {eklenen} · DataFluxor'da bulunamayan: {len(bulunamayan)}")
    for b in bulunamayan: print('  BULUNAMADI:', b)
    sys.exit(0)

main()
