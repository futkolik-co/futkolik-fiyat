"""Mevcut yorumları kartların GÜNCEL verisiyle yeniden denetler (yükseltme sonrası eskiyen yorumları bulur).
Kullanım: python3 -I yorum_kontrol.py site_satirlari.json guncel-kartlar.json futkolik-yorumlar.json is/
Çıktı: is/eskiyen-kartlar.json (yeniden yazılacak kartlar, gunluk_birlestir/talimat ile aynı kart biçiminde)."""
import json,os,subprocess,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from ortak import card
s,g,y,ci=sys.argv[1:5];os.makedirs(ci,exist_ok=True)
d=json.load(open(s,encoding='utf-8'))
son={str(r[17]):r for r in d['base']+d['delta'] if isinstance(r,list) and len(r)>17}
try:son.update({str(r[17]):r for r in json.load(open(g,encoding='utf-8')).get('rows',[]) if isinstance(r,list) and len(r)>17})
except FileNotFoundError:pass
Y=json.load(open(y,encoding='utf-8'))['kartlar']
son={i:r for i,r in son.items() if r[0]!='__remove__'}
kart=[card(son[i]) for i in Y if i in son]
json.dump(kart,open(os.path.join(ci,'kontrol-kartlar.json'),'w',encoding='utf-8'),ensure_ascii=False)
json.dump([dict(id=i,**v) for i,v in Y.items() if i in son],open(os.path.join(ci,'kontrol-yorumlar.json'),'w',encoding='utf-8'),ensure_ascii=False)
p=subprocess.run([sys.executable,'-I',os.path.join(os.path.dirname(os.path.abspath(__file__)),'denetle.py'),os.path.join(ci,'kontrol-kartlar.json'),os.path.join(ci,'kontrol-yorumlar.json'),s],capture_output=True,text=True)
print(p.stdout.strip()[-3000:])
hatali=sorted({l.split('(')[1].split(')')[0] for l in p.stdout.splitlines() if l.startswith('- ') and '(' in l})
json.dump([c for c in kart if c['id'] in hatali],open(os.path.join(ci,'eskiyen-kartlar.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('eskiyen yorum:',len(hatali),hatali)
