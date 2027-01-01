"""FUTKOLIK AI Scout fiyat güncelleyici.
Crawlora'dan FUT.GG konsol ve PC fiyat listelerini çeker, futkolik.co AI Scout
katalogundaki tüm kartları (altın, gümüş, bronz dahil) süzer ve prices.json dosyasına yazar.
"""
import base64, gzip, json, os, re, sys, time, urllib.request
from datetime import datetime, timezone

API = "https://api.crawlora.net/api/v1/futgg/fc27/prices?dataset={}"
SAYFA = "https://futkolik.co/pages/ai-scout"
MIN_REYTING = int(os.environ.get("MIN_REYTING", "0"))
KEY = os.environ.get("CRAWLORA_API_KEY", "").strip()


def getir(url, headers=None, deneme=3):
    for i in range(deneme):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "futkolik-fiyat/1.0", **(headers or {})})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            if i == deneme - 1:
                raise
            print("tekrar deneniyor:", e)
            time.sleep(10)


def fiyat_listesi(dataset):
    veri = json.loads(getir(API.format(dataset), {"x-api-key": KEY}))
    if "data" in veri and isinstance(veri["data"], dict) and "p" in veri["data"]:
        veri = veri["data"]
    ids = [veri["id0"]]
    for d in veri["d"]:
        ids.append(ids[-1] + d)
    if len(ids) != len(veri["p"]):
        raise ValueError(f"{dataset}: id ve fiyat sayısı tutmuyor")
    return {i: p for i, p in zip(ids, veri["p"]) if isinstance(p, int) and p > 0}


def katalog_idleri():
    html = getir(SAYFA).decode("utf-8", "replace")
    m = re.search(r'catalogFullURL="([^"]+)"', html)
    if not m:
        raise ValueError("AI Scout katalog adresi sayfada bulunamadı")
    ham = getir(m.group(1)).decode("ascii", "replace").strip()
    satirlar = json.loads(gzip.decompress(base64.b64decode(ham)))
    for d in re.findall(r'catalogDeltaB64="([^"]+)"', html):  # son eklenen kartlar
        satirlar += [r for r in json.loads(gzip.decompress(base64.b64decode(d.strip()))) if isinstance(r, list)]
    hedef = {int(r[17]) for r in satirlar if len(r) > 17 and isinstance(r[3], int) and r[3] >= MIN_REYTING}
    try:  # her akşam eklenen yeni kartlar
        for r in json.load(open("newcards.json")).get("rows", []):
            if isinstance(r[3], int) and r[3] >= MIN_REYTING and str(r[17]).isdigit():
                hedef.add(int(r[17]))
    except Exception as e:  # noqa: BLE001
        print("yeni kart dosyası okunamadı:", e)
    return hedef


def sikistir(fiyatlar, hedef):
    secili = sorted(i for i in hedef if i in fiyatlar)
    farklar = [secili[0]] + [b - a for a, b in zip(secili, secili[1:])] if secili else []
    return {"i": farklar, "p": [fiyatlar[i] for i in secili]}


def main():
    if not KEY:
        sys.exit("CRAWLORA_API_KEY tanımlı değil")
    hedef = katalog_idleri()
    print("hedef kart:", len(hedef))
    cikti = {
        "source": "Crawlora · FUT.GG",
        "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ps": sikistir(fiyat_listesi("player-prices-ps5"), hedef),
        "pc": sikistir(fiyat_listesi("player-prices-pc"), hedef),
    }
    if len(cikti["ps"]["p"]) < 500 or len(cikti["pc"]["p"]) < 500:
        sys.exit("Çok az fiyat geldi, eski dosya korunuyor")
    with open("prices.json", "w") as f:
        json.dump(cikti, f, separators=(",", ":"))
    print("konsol:", len(cikti["ps"]["p"]), "PC:", len(cikti["pc"]["p"]))


if __name__ == "__main__":
    main()
