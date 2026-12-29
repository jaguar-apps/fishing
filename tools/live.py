"""بيجمع حاجتين حقيقيتين كل نص ساعة ويحطهم في live.json:
قياسات محطات أرصاد المطارات (METAR)، وعناوين آخر أخبار النوات والأرصاد."""
import json, re, sys, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

UA = {"User-Agent": "dalil-alsayad/1.0 (https://github.com/jaguar-apps/fishing)"}
STATIONS = "HEPS,HEBA,HEAX,HEMM,HEAR,HECA,HEGN,HESH,HEAL"
now = time.time()


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read()


def num(v):
    return v if isinstance(v, (int, float)) else None


def metar():
    rows = json.loads(get(f"https://aviationweather.gov/api/data/metar?ids={STATIONS}&format=json&hours=3") or b"[]")
    best = {}
    for m in rows:
        i, t = m.get("icaoId"), num(m.get("obsTime"))
        if not i or not t or num(m.get("lat")) is None:
            continue
        if i not in best or t > best[i]["t"]:
            k = lambda v: round(num(v) * 1.852, 1) if num(v) is not None else None
            best[i] = {"id": i, "t": int(t), "lat": m["lat"], "lon": m["lon"], "wind": k(m.get("wspd")), "gust": k(m.get("wgst")),
                       "dir": num(m.get("wdir")), "temp": num(m.get("temp")), "wx": str(m.get("wxString") or "")[:40]}
    return sorted(best.values(), key=lambda x: x["id"])


REG = {"مطروح": "مطروح|السلوم|العلمين|الساحل الشمالي|الضبعة", "إسكندرية": "[اإ]سكندري|أبو ?قير|برج العرب", "رشيد": "رشيد|[إا]دكو|محافظة البحيرة",
       "كفر الشيخ": "كفر الشيخ|بلطيم|البرلس", "دمياط": "دمياط|ر[أا]س البر|عزبة البرج|جمصة|الدقهلية|المنزلة", "بورسعيد": "بور ?سعيد|بور ?فؤاد",
       "العريش": "العريش|شمال سينا", "البحر الأحمر": "البحر الأحمر|الغردقة|خليج السويس|ميناء السويس|شرم الشيخ|جنوب سينا"}
SEA = re.compile("أمواج|ملاحة|بوغاز|أمطار|رعد|رياح|عاصفة|اضطراب|طقس|الطقس|الصيادين|وقف الصيد|حظر الصيد")
QS = ["نوة الإسكندرية", "هيئة الأرصاد أمواج البحر المتوسط", "دمياط طقس بوغاز", "رأس البر أمواج", "بورسعيد طقس بوغاز", "كفر الشيخ بلطيم طقس صيادين",
      "رشيد بوغاز صيادين", "مطروح طقس أمواج", "العريش ميناء طقس", "البحر الأحمر اضطراب الملاحة"]


def news():
    out, seen, cnt, ok = [], set(), {}, 0
    for q in QS:
        u = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": q + " when:2d", "hl": "ar", "gl": "EG", "ceid": "EG:ar"})
        try:
            items = list(ET.fromstring(get(u)).iter("item"))
            ok += 1
        except Exception:
            continue
        for it in items:
            title, link, src = it.findtext("title") or "", it.findtext("link") or "", it.findtext("source") or ""
            try:
                t = parsedate_to_datetime(it.findtext("pubDate") or "").timestamp()
            except Exception:
                continue
            if src and title.endswith(" - " + src):
                title = title[: -len(src) - 3]
            key = title[:45]
            tags = [k for k, r in REG.items() if re.search(r, title)]
            hit = "نوة" in title or "بوغاز" in title or ((tags or "الأرصاد" in title or "المتوسط" in title) and SEA.search(title))
            if now - t > 48 * 3600 or t > now + 3600 or not hit or "نشرة" in title or key in seen or not link.startswith("https://"):
                continue
            seen.add(key)
            out.append({"t": int(t), "title": title[:160], "src": src[:40], "url": link, "g": tags})
    # لو مصدر البحث وقع في أغلب المناطق، مانقولش "مفيش أخبار"
    if ok < len(QS) - 1:
        data["err"].append(f"news: {ok}/{len(QS)}")
    keep = []
    for x in sorted(out, key=lambda x: -x["t"]):
        ks = x.pop("g") or ["عام"]
        if all(cnt.get(k, 0) >= 5 for k in ks):
            continue
        for k in ks:
            cnt[k] = cnt.get(k, 0) + 1
        keep.append(x)
    return keep[:36]


def fish():
    """أخبار الصيد كرياضة وهواية في آخر 3 شهور"""
    out, seen = [], set()
    for q in ("الاتحاد المصري لرياضة صيد الأسماك", "بطولة صيد الأسماك مصر", "هواة صيد السمك مصر"):
        u = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": q + " when:90d", "hl": "ar", "gl": "EG", "ceid": "EG:ar"})
        for it in ET.fromstring(get(u)).iter("item"):
            title, link, src = it.findtext("title") or "", it.findtext("link") or "", it.findtext("source") or ""
            t = parsedate_to_datetime(it.findtext("pubDate") or "").timestamp()
            if src and title.endswith(" - " + src):
                title = title[: -len(src) - 3]
            if not re.search("بطولة.*صيد|صيد.*بطولة|رياضة صيد|هواة (ال)?صيد|الصيد الرياضي|صيادين هواة", title) or title[:45] in seen or not link.startswith("https://") or t > now + 3600:
                continue
            seen.add(title[:45])
            out.append({"t": int(t), "title": title[:160], "src": src[:40], "url": link})
    return sorted(out, key=lambda x: -x["t"])[:10]


data = {"at": int(now), "metar": [], "news": [], "fish": [], "err": []}
for name, fn in (("metar", metar), ("news", news), ("fish", fish)):
    try:
        data[name] = fn()
    except Exception as e:
        data["err"].append(f"{name}: {type(e).__name__}")
json.dump(data, open(sys.argv[1], "w"), ensure_ascii=False)
print(len(data["metar"]), "stations,", len(data["news"]), "headlines", data["err"])
