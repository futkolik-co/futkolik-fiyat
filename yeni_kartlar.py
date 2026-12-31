"""FUTKOLIK yeni kart havuzu.
Her akşam Crawlora üzerinden FUT.GG'de yeni çıkan FC 27 kartlarını çeker,
AI Scout arşivinde olmayanları AI Scout satır biçimine çevirir ve
newcards.json dosyasına ekler. AI Scout ve Kadro Analizi bu dosyayı okur.
"""
import base64, gzip, json, os, re, sys, time, urllib.request
from datetime import datetime, timedelta, timezone

API = "https://api.crawlora.net/api/v1/futgg/fc27/players?sorts=-created_at&count=100&page={}"
SAYFA = "https://futkolik.co/pages/ai-scout"
KEY = os.environ.get("CRAWLORA_API_KEY", "").strip()
DOSYA = "newcards.json"
ILK_TARIH = "2026-12-25T00:00:00Z"   # AI Scout arşivinin son güncellendiği gün
MAKS_SAYFA = int(os.environ.get("MAKS_SAYFA", "15"))

# Kart arşivindeki eşleşmelerden çıkarılan PlayStyle kimlikleri (belirsiz olanlar bilerek yok)
PLAYSTYLE = {0: "Finesse Shot", 1: "Chip Shot", 2: "Power Shot", 3: "Dead Ball", 5: "Incisive Pass",
             6: "Pinged Pass", 7: "Long Ball Pass", 8: "Tiki Taka", 9: "Whipped Pass", 10: "Jockey",
             11: "Block", 12: "Intercept", 13: "Anticipate", 14: "Slide Tackle", 15: "Bruiser",
             16: "Technical", 17: "Rapid", 19: "First Touch", 20: "Trickster", 21: "Press Proven",
             22: "Quick Step", 23: "Relentless", 25: "Acrobatic", 26: "Long Throw", 34: "Low Driven Shot",
             35: "Aerial Fortress", 36: "Enforcer", 37: "Gamechanger", 38: "Inventive", 39: "Precision Header"}
ROL = {1: "GK Goalkeeper", 2: "GK Sweeper Keeper", 3: "RB Fullback", 4: "RB Falseback", 5: "RB Wingback",
       6: "RB Attacking Wingback", 7: "LB Fullback", 8: "LB Falseback", 9: "LB Wingback",
       10: "LB Attacking Wingback", 11: "CB Defender", 12: "CB Stopper", 13: "CB Ball-Playing Defender",
       14: "CDM Holding", 15: "CDM Centre-Half", 16: "CDM Deep-Lying Playmaker", 17: "CDM Wide Half",
       18: "CM Box-To-Box", 19: "CM Holding", 20: "CM Deep-Lying Playmaker", 21: "CM Playmaker",
       22: "CM Half-Winger", 23: "RM Winger", 24: "RM Wide Midfielder", 25: "RM Wide Playmaker",
       26: "RM Inside Forward", 27: "LM Winger", 28: "LM Wide Midfielder", 29: "LM Wide Playmaker",
       30: "LM Inside Forward", 31: "CAM Playmaker", 32: "CAM Shadow Striker", 33: "CAM Half-Winger",
       34: "CAM Classic 10", 35: "RW Winger", 36: "RW Inside Forward", 37: "RW Wide Playmaker",
       38: "LW Winger", 39: "LW Inside Forward", 41: "ST Advanced Forward", 42: "ST Poacher",
       43: "ST False 9", 44: "ST Target Forward", 45: "GK Ball-Playing Keeper", 46: "RB Inverted Wingback",
       47: "LB Inverted Wingback", 48: "CB Wide Back", 49: "CDM Box Crasher"}
KUCUK = {"of", "the", "for", "to", "and"}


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
            time.sleep(15)


def katalog_idleri():
    html = getir(SAYFA).decode("utf-8", "replace")
    url = re.search(r'catalogFullURL="([^"]+)"', html).group(1)
    ids = set()
    for ham in [getir(url).decode("ascii", "replace")] + re.findall(r'catalogDeltaB64="([^"]+)"', html):
        for r in json.loads(gzip.decompress(base64.b64decode(ham.strip()))):
            if isinstance(r, list) and len(r) > 17 and r[17]:
                ids.add(str(r[17]))
    if len(ids) < 20000:
        raise ValueError("AI Scout arşivi eksik okundu")
    return ids


def ad(v):
    return v.get("name") if isinstance(v, dict) else v


def nadirlik(c):
    s = " ".join(w if w.isupper() and len(w) <= 3 and w != "ICON" else w.capitalize() for w in str(c.get("rarityName") or "").split())
    s = " ".join(w.lower() if i and w.lower() in KUCUK else w for i, w in enumerate(s.split()))
    return s or "Özel"


def satir(c, bugun):
    f = c.get("faceStatsV2") or {}
    gk = c.get("position") == "GK"
    yuz = ["gkFaceDiving", "gkFaceHandling", "gkFaceKicking", "gkFaceReflexes", "gkFaceSpeed", "gkFacePositioning"] if gk else \
          ["facePace", "faceShooting", "facePassing", "faceDribbling", "faceDefending", "facePhysicality"]
    if any(not isinstance(f.get(k), int) for k in yuz):
        return None
    ps = [PLAYSTYLE[i] + "+" for i in c.get("playStylePlusEaIds") or [] if i in PLAYSTYLE] + \
         [PLAYSTYLE[i] for i in c.get("playStyleEaIds") or [] if i in PLAYSTYLE]
    rp, rpp = c.get("rolesPlus") or [], c.get("rolesPlusPlus") or []
    roller = [ROL[i % 100] + "+" for i in rp if i % 100 in ROL] + [ROL[i % 100] + "++" for i in rpp if i % 100 in ROL]
    nad = nadirlik(c)
    ovr = c.get("overall")
    if c.get("isIcon"):
        kat = "icon"
    elif c.get("isHero"):
        kat = "hero"
    elif nad in ("Gold", "Silver", "Bronze", "Common", "Rare"):
        kat = "gold" if ovr >= 75 else "silver" if ovr >= 65 else "bronze"
        nad = kat.capitalize()
    else:
        kat = "promo"
    tam = " ".join(x for x in [c.get("firstName"), c.get("lastName")] if x)
    return [c.get("cardName") or c.get("commonName") or tam, tam, nad, ovr, c.get("position"),
            [p for p in (c.get("alternativePositions") or []) if isinstance(p, str)],
            "EA FC ICONS" if kat == "icon" else "HERO" if kat == "hero" else ((ad(c.get("club")) or ad(c.get("uniqueClub")) or "") + (" (Women's)" if c.get("gender") == 2 else "")), "".join(f"{f[k]:02d}" for k in yuz), "",
            c.get("skillMoves"), c.get("weakFoot"), str(c.get("foot") or "").lower(), c.get("height"), "",
            ", ".join(ps), ", ".join(roller), "https://www.fut.gg" + str(c.get("url") or ""),
            str(c["eaId"]), "Crawlora · FUT.GG", bugun, "summary", str(c.get("basePlayerEaId") or ""), kat,
            {"roles_plus_ids": rp, "roles_plus_plus_ids": rpp, "nation": str(ad(c.get("nation")) or "").lower(),
             "league": str(ad(c.get("league")) or "").lower(), "created_at": c.get("createdAt"),
             "image": c.get("cardImageUrl"), "accelerate_type": c.get("accelerateType")}]


def main():
    if not KEY:
        sys.exit("CRAWLORA_API_KEY tanımlı değil")
    try:
        eski = json.load(open(DOSYA))
    except Exception:  # noqa: BLE001
        eski = {"rows": [], "until": ILK_TARIH}
    katalog = katalog_idleri()
    var = {r[17]: r for r in eski.get("rows", []) if r[17] not in katalog}
    sinir = datetime.fromisoformat(eski.get("until", ILK_TARIH).replace("Z", "+00:00")) - timedelta(hours=6)
    bugun = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    en_yeni, eklenen, sayfa = None, 0, 0
    while sayfa < MAKS_SAYFA:
        sayfa += 1
        veri = json.loads(getir(API.format(sayfa), {"x-api-key": KEY}))
        while isinstance(veri, dict) and isinstance(veri.get("data"), dict):
            veri = veri["data"]
        kartlar = [c for c in (veri.get("data") or veri.get("items") or []) if isinstance(c, dict)]
        if sayfa == 1:
            print("yanıt alanları:", list(veri)[:10], "kart:", len(kartlar))
        if not kartlar:
            break
        eskiye_ulasti = False
        for c in kartlar:
            t = datetime.fromisoformat(str(c.get("createdAt")).replace("Z", "+00:00"))
            en_yeni = max(en_yeni or t, t)
            if t < sinir:
                eskiye_ulasti = True
                continue
            i = str(c.get("eaId"))
            if i in katalog or c.get("isEvolutionPlayerItem") or c.get("holographicType"):
                continue
            r = satir(c, bugun)
            if r and isinstance(r[3], int) and 40 <= r[3] <= 99 and r[4]:
                eklenen += i not in var
                var[i] = r
        if eskiye_ulasti or not veri.get("next"):
            break
    cikti = {"source": "Crawlora · FUT.GG", "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "until": (en_yeni or sinir).strftime("%Y-%m-%dT%H:%M:%SZ"), "rows": list(var.values())}
    with open(DOSYA, "w") as f:
        json.dump(cikti, f, ensure_ascii=False, separators=(",", ":"))
    print("okunan sayfa:", sayfa, "yeni eklenen:", eklenen, "toplam yeni kart:", len(var))


if __name__ == "__main__":
    main()
