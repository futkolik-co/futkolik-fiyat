"""FUTKOLİK güncel kart satırları.
Kullanım: python3 -I guncel_uret.py site_satirlari.json newcards.json guncel-kartlar.json dfx*.json
guncel-kartlar.json varsa önceki satırlar korunur, üstüne yeni DataFluxor verisiyle gelen değişiklikler eklenir
(günlük çalışmada dfx için updated_since = 2 gün önce yeterli).
site_satirlari.json: {"base":[...],"delta":[...]} — sitenin o anki katalog + delta satırları.
DataFluxor kataloğuyla karşılaştırır. Yükseltme alan (reyting, ana/detay stat, yetenek, zayıf ayak,
oyun stili, rol) ve bilgisi eksik (detay stat, koşu tarzı, rol, oyun stili) kartların düzeltilmiş
satırlarını guncel-kartlar.json'a yazar. Site bu satırları eskilerinin yerine kullanır.
Veri uydurmaz: DataFluxor'da olmayan alan değiştirilmez."""
import json,sys,copy
ATTR=['Hızlanma','Sprint hızı','Hücum pozisyonu','Bitiricilik','Şut gücü','Uzaktan şut','Vole','Penaltı','Görüş','Orta','Frikik','Kısa pas','Uzun pas','Falso','Çeviklik','Denge','Reaksiyon','Top kontrolü','Dripling','Soğukkanlılık','Top kesme','Kafa vuruşu','Savunma farkındalığı','Ayakta müdahale','Kayarak müdahale','Sıçrama','Dayanıklılık','Güç','Agresiflik','Uçma','Top tutma','Ayakla oyun','Refleks','Pozisyon alma']
MAP={'acceleration':'Hızlanma','sprint_speed':'Sprint hızı','positioning':'Hücum pozisyonu','finishing':'Bitiricilik','shot_power':'Şut gücü','long_shots':'Uzaktan şut','volleys':'Vole','penalties':'Penaltı','vision':'Görüş','crossing':'Orta','fk_accuracy':'Frikik','short_passing':'Kısa pas','long_passing':'Uzun pas','curve':'Falso','agility':'Çeviklik','balance':'Denge','reactions':'Reaksiyon','ball_control':'Top kontrolü','dribbling':'Dripling','composure':'Soğukkanlılık','interceptions':'Top kesme','heading_accuracy':'Kafa vuruşu','defensive_awareness':'Savunma farkındalığı','standing_tackle':'Ayakta müdahale','sliding_tackle':'Kayarak müdahale','jumping':'Sıçrama','stamina':'Dayanıklılık','strength':'Güç','aggression':'Agresiflik','gk_diving':'Uçma','gk_handling':'Top tutma','gk_kicking':'Ayakla oyun','gk_reflexes':'Refleks','gk_positioning':'Pozisyon alma'}
ROL={1:"GK Goalkeeper",2:"GK Sweeper Keeper",3:"RB Fullback",4:"RB Falseback",5:"RB Wingback",6:"RB Attacking Wingback",7:"LB Fullback",8:"LB Falseback",9:"LB Wingback",10:"LB Attacking Wingback",11:"CB Defender",12:"CB Stopper",13:"CB Ball-Playing Defender",14:"CDM Holding",15:"CDM Centre-Half",16:"CDM Deep-Lying Playmaker",17:"CDM Wide Half",18:"CM Box-To-Box",19:"CM Holding",20:"CM Deep-Lying Playmaker",21:"CM Playmaker",22:"CM Half-Winger",23:"RM Winger",24:"RM Wide Midfielder",25:"RM Wide Playmaker",26:"RM Inside Forward",27:"LM Winger",28:"LM Wide Midfielder",29:"LM Wide Playmaker",30:"LM Inside Forward",31:"CAM Playmaker",32:"CAM Shadow Striker",33:"CAM Half-Winger",34:"CAM Classic 10",35:"RW Winger",36:"RW Inside Forward",37:"RW Wide Playmaker",38:"LW Winger",39:"LW Inside Forward",40:"LW Wide Playmaker",41:"ST Advanced Forward",42:"ST Poacher",43:"ST False 9",44:"ST Target Forward",45:"GK Ball-Playing Keeper",46:"RB Inverted Wingback",47:"LB Inverted Wingback",48:"CB Wide Back",49:"CDM Box Crasher"}
SAHA=ATTR[:29];KALECI=ATTR[29:]
def dec(s):
    o={}
    for i,a in enumerate(ATTR):
        p=str(s or '')[2*i:2*i+2]
        if p.isdigit():o[a]=int(p)
    return o
def liste(s):return {x.strip() for x in str(s or '').split(',') if x.strip()}
def norm(s):return {x.lower().replace('-',' ') for x in liste(s)}
def main():
    d=json.load(open(sys.argv[1],encoding='utf-8'))
    son={}
    for r in d['base']+d['delta']:
        if isinstance(r,list) and len(r)>17 and r[0]!='__remove__':son[str(r[17])]=r
    try:
        for r in json.load(open(sys.argv[2],encoding='utf-8')).get('rows',[]):
            if isinstance(r,list) and len(r)>17 and str(r[17]) not in son:son[str(r[17])]=r
    except FileNotFoundError:pass
    onceki={}
    try:
        for r in json.load(open(sys.argv[3],encoding='utf-8')).get('rows',[]):
            if isinstance(r,list) and len(r)>17 and str(r[17]) in son:onceki[str(r[17])]=r;son[str(r[17])]=r
    except FileNotFoundError:pass
    dfx={}
    for f in sys.argv[4:]:
        x=json.load(open(f,encoding='utf-8'));x=x.get('data',x)
        for c in x.get('cards',[]):dfx[str(c['ea_id'])]=c
    out=[];say={}
    def not_(k):say[k]=say.get(k,0)+1
    for i,r in son.items():
        if r[0]=='__remove__':continue   # Çağrı'nın kaldırttığı kart: dokunma, kaldırma satırı korunur
        c=dfx.get(i)
        if not c or c.get('replaced'):continue
        det=c.get('details') or {};n=copy.deepcopy(r);deg=set();gk=r[4]=='GK'
        st=c.get('stats') or {}
        if not gk and all(isinstance(st.get(k),int) for k in ['pac','sho','pas','dri','def','phy']):
            yuz=''.join(f"{st[k]:02d}" for k in ['pac','sho','pas','dri','def','phy'])
            if yuz!=str(r[7]):n[7]=yuz;deg.add('ana stat')
        if gk and all(isinstance(st.get(k),int) for k in ['div','han','kic','ref','spd','pos']):
            yuz=''.join(f"{st[k]:02d}" for k in ['div','han','kic','ref','spd','pos'])
            if yuz!=str(r[7]):n[7]=yuz;deg.add('ana stat')
        if isinstance(c.get('rating'),int) and c['rating']!=r[3]:n[3]=c['rating'];deg.add('reyting')
        ds=det.get('detailed_stats') or {}
        if ds:
            m={MAP[k]:v for k,v in ds.items() if k in MAP and isinstance(v,int)}
            gerek=KALECI if gk else SAHA
            if all(a in m for a in gerek):
                eski=dec(r[8]);yeni=''.join(f"{m[a]:02d}" if a in m else (f"{eski[a]:02d}" if a in eski else '--') for a in ATTR)
                if yeni!=str(r[8]):
                    n[8]=yeni;deg.add('detay stat' if all(a in eski for a in gerek) else 'eksik detay stat')
                    if len(n)>20 and n[20]=='summary':n[20]='detail'
        if not isinstance(r[12],int) and isinstance(c.get('height_cm'),int):n[12]=c['height_cm'];deg.add('eksik boy')
        for k,j,ad in [('skills',9,'yetenek'),('weak_foot',10,'zayıf ayak')]:
            if isinstance(c.get(k),int) and c[k]!=r[j]:n[j]=c[k];deg.add(ad)
        if det.get('play_styles') is not None or det.get('play_styles_plus') is not None:
            ps=[p['name']+'+' for p in det.get('play_styles_plus') or [] if p.get('name')]+[p['name'] for p in det.get('play_styles') or [] if p.get('name')]
            if ps and norm(', '.join(ps))!=norm(r[14]):n[14]=', '.join(ps);deg.add('oyun stili' if liste(r[14]) else 'eksik oyun stili')
        rp=[ROL[p['id']%100]+'+' for p in det.get('roles_plus') or [] if p.get('id',0)%100 in ROL]+[ROL[p['id']%100]+'++' for p in det.get('roles_plus_plus') or [] if p.get('id',0)%100 in ROL]
        if rp and norm(', '.join(rp))!=norm(r[15]):n[15]=', '.join(rp);deg.add('rol' if liste(r[15]) else 'eksik rol')
        if len(n)>23 and isinstance(n[23],dict) and det.get('accelerate_type') in ('EXPLOSIVE','LENGTHY','CONTROLLED') and n[23].get('accelerate_type')!=det['accelerate_type']:
            n[23]=dict(n[23]);deg.add('koşu tarzı' if n[23].get('accelerate_type') else 'eksik koşu tarzı');n[23]['accelerate_type']=det['accelerate_type']
        elif len(n)==23 and det.get('accelerate_type') in ('EXPLOSIVE','LENGTHY','CONTROLLED'):
            n.append({'accelerate_type':det['accelerate_type']});deg.add('eksik koşu tarzı')
        if deg:
            out.append(n)
            for k in deg:not_(k)
    yeni={str(n[17]) for n in out}
    out=[r for i,r in onceki.items() if i not in yeni]+out
    json.dump({'kaynak':'DataFluxor','adet':len(out),'rows':out},open(sys.argv[3],'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
    print('güncel satır (toplam):',len(out),'· bu çalışmada değişen:',len(yeni),dict(sorted(say.items())))
main()
