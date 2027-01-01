# FUTKOLİK kart yorumu — günlük güncelleme

Amaç: Sitede (AI Scout, Kadro Analizi) yorumu olmayan promo / ikon / kahraman kartı kalmasın.
Yorumlar `futkolik-yorumlar.json` dosyasında. Site bu dosyayı her açılışta okur; yorumu olmayan kartta kutu gösterilmez ("eksik bilgi" yazısı asla çıkmaz).

## Kim ne yapar
- **GPT (ChatGPT, Çağrı'nın Chrome'u):** Yorumu yazar. Ne yazacağı `talimat.txt` içinde; otomatik her dosyanın başına ekler. GPT'nin ayrıca bir şey hatırlaması gerekmez.
- **Claude:** Yeni kartları bulur, GPT'yi yönetir, her yorumu `denetle.py` ile denetler, biçimi `normallestir.py` ile tek kalıba çevirir, geçenleri GitHub'a yükler. GPT bir kartta 3 turda geçemezse o kartı Claude aynı talimatla kendisi yazar ve aynı denetimden geçirir.
- **Çağrı:** Bir şey yapmaz. Bilgisayarı ve Chrome açık kalırsa her şey otomatik.

## Her gece (21:05 yeni kartlar → yaklaşık 21:40)
1. `newcards.json` ve `futkolik-yorumlar.json` dosyalarını bu depodan indir.
2. `python3 -I gunluk_hazirla.py newcards.json futkolik-yorumlar.json is/` → "YENİ KART YOK" ise bitir.
3. Chrome'da yeni bir ChatGPT sekmesi aç. Sayfaya gizli bir dosya girişi ekle, `is/fk-veri.json` dosyasını ona yükle (`window.FKV` olur). Önce eski sonuçları temizle:
   `['fk_yorum','fk_fail','fk_bitti','fk_log'].forEach(k=>localStorage.removeItem(k))`
4. `fk-surucu.js` içeriğini javascript aracıyla doğrudan çalıştır (sayfa eval'i engeller, dosya yüklemek yetmez). Otomatik 40'lık partilerle GPT'ye yazdırır, tarayıcıda ön denetim yapar, hatalıları GPT'ye düzelttirir.
5. `localStorage.fk_bitti` true olunca `JSON.parse(localStorage.fk_yorum)` nesnesini al, `is/gelen.json` olarak kaydet.
6. `python3 -I gunluk_birlestir.py is/kartlar.json is/gelen.json futkolik-yorumlar.json is/yeni.json` → GEÇEMEDİ listesindeki kartları Claude `talimat.txt`'ye göre kendisi yazar, `is/gelen.json`'a ekler, 6. adımı tekrarlar. GEÇEMEDİ 0 olana kadar.
7. `is/yeni.json` dosyasını Chrome'da `github.com/futkolik-co/futkolik-fiyat/upload/main` sayfasından `futkolik-yorumlar.json` adıyla yükle (dosya yüklendikten sonra birkaç saniye bekle, sonra commit). Commit geçmişinde gördükten sonra ham dosyayı indirip karşılaştır.
8. **Kimya verisini tamamla** (GPT gerekmez, Claude yapar): `futkolik-kimya.json` dosyasını bu depodan indir. DataFluxor bağlantısıyla `datafluxor_catalog_page` aracını `updated_since` = 2 gün önce, `limit` 1000 ile çağır (gerekirse `offset` ile devam et, aynı `snapshot`). Sonuçları `is/dfx1.json`, `is/dfx2.json`… olarak kaydet. Ardından:
   `python3 -I kimya_gunluk.py futkolik-kimya.json newcards.json is/dfx*.json`
   Böylece yeni kartların ayrıntılı statları, koşu tarzı ve kadın kart bilgisi sitedeki kimya kutusuna eklenir. "BULUNAMADI" satırı varsa o kartları ertesi gece tekrar dene (DataFluxor bazen kartı birkaç saat geç ekler). Dosyayı 7. adımdaki gibi `futkolik-kimya.json` adıyla yükle.
9. Kısa rapor: kaç yeni kart, kaçını GPT yazdı, kaçını Claude yazdı, kimya ek verisi kaç kart, bulunamayan var mı, hata var mı.

## Kurallar
- Yorumu denetimden geçmeyen kart siteye girmez. Uydurma stat, olmayan oyun stili, yanlış mevki/rol, yasak ifade (fiyat, meta, efsane…) olamaz.
- Yeni kartlarda `newcards.json` içinde detay stat yoktur (sadece 6 ana stat); kimya kutusu bunları 8. adımda DataFluxor'dan alır. Yorum yazarken yine ana statlar, oyun stilleri, roller, yıldızlar, boy ve hızlanma tipiyle yazılır.
- Holografik kartlar sitede normal kartın yorumunu `esler` tablosundan alır (statlar birebir aynıysa).
- Bilgisayar kapalıysa / Chrome yoksa: yeni kartları yine Claude yazar ve denetler ama GitHub'a yükleme Chrome gerektirdiği için yükleme bir sonraki gece yapılır; Çağrı'ya bildirilir.
