// FUTKOLİK yorum otomatiği — ChatGPT sekmesinde çalışır. GPT yazar, bu kod denetler.
(() => {
  if (window.FK_RUNNING) return 'zaten çalışıyor';
  const V = window.FKV || JSON.parse(localStorage.getItem('fk_veri'));
  const BOY = 40, MAX_DUZELTME = 2, BEKLE_MS = 7 * 60 * 1000;
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const ld = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d } catch { return d } };
  const sv = (k, v) => localStorage.setItem(k, JSON.stringify(v));
  const log = m => { const L = ld('fk_log', []); L.push(new Date().toLocaleTimeString('tr-TR') + ' ' + m); sv('fk_log', L.slice(-80)); };
  const STILLER = new Set(V.stiller);
  const YASAK = ['fiyat', 'coin', 'piyasa', 'meta', 'en iyi kart', 'kesinlikle', 'efsane', 'tereyağı', 'uçuyor', 'mutlaka al', '%', 'gerçek hayatta', 'kariyer'];
  const ALAN = ['id', 'tip', 'ozet', 'guclu', 'zayif', 'en_iyi_mevki', 'rol'];
  const HUCUM = new Set(['ST', 'CF', 'LW', 'RW', 'CAM', 'LM', 'RM']);
  const SAV_STAT = new Set(['Top kesme', 'Savunma farkındalığı', 'Ayakta müdahale', 'Kayarak müdahale', 'Defans']);
  const BEK = new Set(['CB', 'LB', 'RB', 'LWB', 'RWB', 'CDM']);
  const HUC_STAT = new Set(['Bitiricilik', 'Vole', 'Penaltı', 'Frikik', 'Falso', 'Uzaktan şut', 'Hücum pozisyonu', 'Şut', 'Şut gücü']);
  const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const wb = s => new RegExp('(?<![\\p{L}\\p{N}])' + esc(s) + '(?![\\p{L}\\p{N}])', 'iu');

  function denetle(c, y) {
    const H = [];
    const eksik = ALAN.filter(a => !(a in y));
    if (eksik.length) return ['eksik alan: ' + eksik.join(', ')];
    const fazla = Object.keys(y).filter(a => !ALAN.includes(a));
    if (fazla.length) H.push('fazla alan: ' + fazla.join(', '));
    if (!Array.isArray(y.guclu) || y.guclu.length !== 3) H.push('guclu tam 3 madde olmalı');
    if (!Array.isArray(y.zayif) || y.zayif.length < 1 || y.zayif.length > 2) H.push('zayif 1-2 madde olmalı');
    const mev = [c.mevki, ...c.alt_mevkiler];
    if (!mev.includes(y.en_iyi_mevki)) H.push(`en_iyi_mevki '${y.en_iyi_mevki}' kartta yok (${mev.join(', ')})`);
    if (!c.roller.includes(y.rol)) H.push(`rol '${y.rol}' kartın rollerinde yok`);
    else if (!y.rol.startsWith(y.en_iyi_mevki + ' ')) H.push(`rol '${y.rol}' seçilen mevkiyle uyuşmuyor`);
    const metin = [y.tip, y.ozet, ...(y.guclu || []), ...(y.zayif || [])].map(String);
    const tum = metin.join(' '), low = tum.toLocaleLowerCase('tr');
    YASAK.forEach(w => { if (low.includes(w)) H.push(`yasak ifade: '${w}'`) });
    if ((String(y.ozet).trim() + ' ').match(/[.!?](\s|$)/g)?.length > 2) H.push('ozet 2 cümleden uzun');
    [...(y.guclu || []), ...(y.zayif || [])].forEach(m => { if (String(m).split(/\s+/).length > 12) H.push(`madde 12 kelimeden uzun: '${m}'`) });
    const deg = new Set([...Object.values(c.ana_statlar), ...Object.values(c.detay_statlar), c.reyting, c.yetenek_yildiz, c.zayif_ayak, c.boy_cm].filter(Boolean));
    (tum.match(/\d+/g) || []).forEach(n => { if (!deg.has(+n)) H.push(`'${n}' rakamı kart verisinde yok`) });
    const SAYI = { bir: 1, iki: 2, 'üç': 3, 'dört': 4, 'beş': 5 };
    for (const m of low.matchAll(/(bir|iki|üç|dört|beş|[1-5])\s*yıldız(?:lı)?\s*(yetenek(?:\s+ve\s+zayıf\s+ayak)?|zayıf\s+ayak)?/g)) {
      const n = SAYI[m[1]] || +m[1], ne = m[2] || '';
      if (ne.startsWith('yetenek') && c.yetenek_yildiz !== n) H.push(`yetenek ${c.yetenek_yildiz} yıldız, '${m[0].trim()}' yazılmış`);
      if (ne.includes('zayıf') && c.zayif_ayak !== n) H.push(`zayıf ayak ${c.zayif_ayak} yıldız, '${m[0].trim()}' yazılmış`);
      if (!ne && c.yetenek_yildiz !== n && c.zayif_ayak !== n) H.push(`'${m[0].trim()}' kartın yıldızlarıyla uyuşmuyor`);
    }
    const kst = new Set(c.oyun_stilleri.map(p => p.replace(/\++$/, '')));
    STILLER.forEach(s => { if (!kst.has(s) && new RegExp('\\b' + esc(s) + '\\b', 'i').test(tum)) H.push(`kartta olmayan oyun stili: '${s}'`) });
    for (const m of tum.matchAll(/([A-Z][A-Za-z ]+?)\+/g)) { const p = m[1].trim(); if (kst.has(p) && !c.oyun_stilleri.includes(p + '+')) H.push(`'${p}+' kartta + seviyesinde değil`) }
    const izin = new Set([...STILLER, ...c.roller.map(x => x.replace(/^[A-Z]{2,3} |\++$/g, '')), ...c.ad.split(' ')]);
    metin.forEach(t => { for (const m of t.matchAll(/\b([A-Z][a-z0-9']+(?: [A-Z][a-z0-9']+)+|[A-Z][a-z]+)(\+*)/g)) { const te = m[1]; if ((te.includes(' ') || m[2]) && !izin.has(te) && !te.split(' ').every(w => izin.has(w))) H.push(`bilinmeyen İngilizce terim: '${te}${m[2]}'`) } });
    const st = { ...c.ana_statlar, ...c.detay_statlar };
    const adlar = Object.keys(st).sort((a, b) => b.length - a.length);
    const anilan = m => { let t = String(m); const b = []; for (const s of adlar) { const r = wb(s); if (r.test(t)) { b.push(s); t = t.replace(new RegExp(r.source, 'giu'), '') } } return b };
    (y.guclu || []).forEach(m => anilan(m).forEach(s => { if (st[s] < 80) H.push(`güçlü yön '${s}' ama değeri ${st[s]}`) }));
    (y.zayif || []).forEach(m => anilan(m).forEach(s => {
      if (st[s] >= 80) H.push(`zayıf yön '${s}' ama değeri ${st[s]}`);
      if (HUCUM.has(y.en_iyi_mevki) && SAV_STAT.has(s)) H.push(`zayıf yön '${s}' ${y.en_iyi_mevki} için önemsiz`);
      if (BEK.has(y.en_iyi_mevki) && HUC_STAT.has(s)) H.push(`zayıf yön '${s}' ${y.en_iyi_mevki} için önemsiz`);
    }));
    return H;
  }

  const q = s => document.querySelector(s);
  const btn = re => [...document.querySelectorAll('button')].find(b => re.test(b.getAttribute('aria-label') || ''));
  const mesgul = () => !!btn(/durdur|stop/i);
  const sayi = id => { const T = document.body.innerText; let i = -1, n = 0; while ((i = T.indexOf(id, i + 1)) >= 0) n++; return n };
  function sonDizi(id) {
    const T = document.body.innerText; const p = T.lastIndexOf('"' + id + '"'); if (p < 0) return null;
    const s = T.lastIndexOf('[', p); let d = 0;
    for (let k = s; k < T.length; k++) { if (T[k] === '[') d++; else if (T[k] === ']' && !--d) { try { return JSON.parse(T.slice(s, k + 1)) } catch { return null } } }
    return null;
  }
  async function yeniSohbet() {
    const b = [...document.querySelectorAll('button,a')].find(e => /Yeni sohbet/.test(e.getAttribute('aria-label') || e.innerText || '') && e.offsetParent);
    if (b) b.click(); await sleep(2500);
  }
  const gorunur = e => e && e.offsetParent !== null && e.getClientRects().length > 0;
  const kutu = () => [...document.querySelectorAll('.ProseMirror')].filter(gorunur).pop();
  const form = el => el.closest('form') || el.closest('[class*="composer"]') || document;
  async function gonder(metin, dosya) {
    const el = kutu(); if (!el) throw Error('yazı kutusu yok');
    const F = form(el);
    if (dosya) {
      const inp = [...F.querySelectorAll('input[type=file]')].find(i => i.getAttribute('aria-label') === 'Dosya ekle') ||
        [...document.querySelectorAll('input[type=file]')].filter(i => i.getAttribute('aria-label') === 'Dosya ekle').pop();
      const dt = new DataTransfer(); dt.items.add(dosya); inp.files = dt.files; inp.dispatchEvent(new Event('change', { bubbles: true }));
      await sleep(6000);
    }
    el.focus(); document.execCommand('selectAll'); document.execCommand('insertText', false, metin); await sleep(800);
    for (let i = 0; i < 20; i++) { const g = [...F.querySelectorAll('button')].find(b => /^Gönder$/.test(b.getAttribute('aria-label') || '')) || btn(/^Gönder$/); if (g && !g.disabled) { g.click(); return } await sleep(1500) }
    throw Error('Gönder butonu aktif olmadı');
  }
  async function cevapBekle(id, once) {
    const t0 = Date.now(); let son = null, sabit = 0;
    while (Date.now() - t0 < BEKLE_MS) {
      await sleep(6000);
      if (!window.FK_RUNNING) throw Error('durduruldu');
      if (sayi(id) <= once || mesgul()) continue;
      const d = sonDizi(id); const k = d && JSON.stringify(d);
      if (k && k === son) { if (++sabit >= 1) return d } else { son = k; sabit = 0 }
    }
    throw Error('cevap zaman aşımı');
  }

  async function parti(kartlar) {
    const harita = Object.fromEntries(kartlar.map(c => [c.id, c]));
    const onay = ld('fk_yorum', {});
    let bekleyen = kartlar.slice();
    await yeniSohbet();
    const dosya = new File([V.talimat + JSON.stringify(kartlar) + '\n'], 'futkolik-kartlar.txt', { type: 'text/plain' });
    let mesaj = `Ekteki dosyadaki talimatları harfiyen uygula. Dosyadaki ${kartlar.length} kartın hepsi için değerlendirme yaz. Cevap olarak SADECE JSON dizisini ver, başka hiçbir şey yazma.`;
    for (let tur = 0; tur <= MAX_DUZELTME && bekleyen.length; tur++) {
      const ilk = bekleyen[0].id, once = sayi(ilk);
      await gonder(mesaj, tur === 0 ? dosya : null);
      const d = await cevapBekle(ilk, once);
      const hatalar = {};
      const gelen = new Set();
      for (const y of d) {
        const c = harita[String(y.id)]; if (!c || !bekleyen.some(b => b.id === c.id)) continue;
        gelen.add(c.id);
        const H = denetle(c, y);
        if (H.length) hatalar[c.id] = H; else onay[c.id] = Object.fromEntries(ALAN.slice(1).map(a => [a, y[a]]));
      }
      bekleyen.forEach(c => { if (!gelen.has(c.id)) hatalar[c.id] = ['bu kart cevapta yok, atlanmış'] });
      sv('fk_yorum', onay);
      bekleyen = bekleyen.filter(c => hatalar[c.id]);
      log(`tur ${tur}: ${Object.keys(onay).length} onaylı toplam, ${bekleyen.length} hatalı`);
      if (!bekleyen.length) break;
      mesaj = 'Denetimden geçmeyen kartlar var. Hatalar:\n' + bekleyen.map(c => `- ${c.ad} ${c.reyting} (${c.surum}): ${hatalar[c.id].join('; ')}`).join('\n') +
        `\n\nTüm kurallar aynen geçerli. SADECE bu ${bekleyen.length} kart için düzeltilmiş JSON dizisini ver (id'ler aynen), başka hiçbir şey yazma.`;
    }
    if (bekleyen.length) { const F = ld('fk_fail', {}); bekleyen.forEach(c => F[c.id] = 1); sv('fk_fail', F); log(`${bekleyen.length} kart 3 turda geçemedi, sona bırakıldı`) }
  }

  window.FK_RUNNING = true;
  (async () => {
    log('otomatik başladı');
    try {
      const denendi = new Set(); let hataSay = 0;
      for (let geri = 0; geri < 2; geri++) {
        while (window.FK_RUNNING) {
          const onay = ld('fk_yorum', {}), F = ld('fk_fail', {});
          const kalan = V.kartlar.filter(c => !onay[c.id] && (geri ? F[c.id] && !denendi.has(c.id) : !F[c.id]));
          if (!kalan.length) break;
          const p = kalan.slice(0, BOY); p.forEach(c => denendi.add(c.id));
          if (geri) { const F2 = ld('fk_fail', {}); p.forEach(c => delete F2[c.id]); sv('fk_fail', F2) }
          try { await parti(p); hataSay = 0 }
          catch (e) { if (e.message === 'durduruldu' || ++hataSay >= 3) throw e; log('hata, 1 dk sonra tekrar: ' + e.message); await sleep(60000) }
        }
        if (!geri) log('ana tur bitti, geçemeyenler bir kez daha deneniyor');
      }
      if (!window.FK_RUNNING) throw Error('durduruldu');
      log('BİTTİ: ' + Object.keys(ld('fk_yorum', {})).length + ' kart onaylı'); sv('fk_bitti', true);
    } catch (e) { log('DURDU: ' + e.message) }
    window.FK_RUNNING = false;
  })();
  return 'başladı';
})()
