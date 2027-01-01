"""Sitenin AI Scout kart satırlarını (ana katalog + delta) indirir.
Kullanım: python3 -I site_satirlari.py site_satirlari.json"""
import base64,gzip,json,re,sys,urllib.request
def al(u):
    q=urllib.request.Request(u,headers={'User-Agent':'futkolik-araclar/1.0'})
    with urllib.request.urlopen(q,timeout=90) as r:return r.read()
h=al('https://futkolik.co/pages/ai-scout').decode('utf-8','replace')
url=re.search(r'catalogFullURL="([^"]+)"',h).group(1)
base=json.loads(gzip.decompress(base64.b64decode(al(url).decode('ascii').strip())))
delta=[]
for b in re.findall(r'catalogDeltaB64="([^"]+)"',h):delta+=json.loads(gzip.decompress(base64.b64decode(b.strip())))
if len(base)<20000:sys.exit('Katalog eksik indi: %d'%len(base))
json.dump({'base':base,'delta':delta},open(sys.argv[1],'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print('site satırları:',len(base),'+',len(delta))
