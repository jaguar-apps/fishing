"""بيجمع حاجتين حقيقيتين كل نص ساعة ويحطهم في live.json:
قياسات محطات أرصاد المطارات (METAR)، وعناوين آخر أخبار النوات والأرصاد."""
import json, sys, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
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


def news():
    out, seen = [], set()
    for q in ("نوة الإسكندرية", "هيئة الأرصاد أمواج البحر المتوسط", "دمياط طقس بوغاز"):
        u = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": q + " when:2d", "hl": "ar", "gl": "EG", "ceid": "EG:ar"})
        for it in ET.fromstring(get(u)).iter("item"):
            title, link, src = it.findtext("title") or "", it.findtext("link") or "", it.findtext("source") or ""
            try:
                t = parsedate_to_datetime(it.findtext("pubDate") or "").timestamp()
            except Exception:
                continue
            if src and title.endswith(" - " + src):
                title = title[: -len(src) - 3]
            key = title[:45]
            hit = "نوة" in title or "بوغاز" in title or ("الأرصاد" in title and any(w in title for w in ("أمواج", "الأمواج", "ملاحة", "أمطار", "رعد", "رياح", "عاصفة")))
            if now - t > 48 * 3600 or t > now + 3600 or not hit or "نشرة" in title or key in seen or not link.startswith("https://"):
                continue
            seen.add(key)
            out.append({"t": int(t), "title": title[:160], "src": src[:40], "url": link})
    return sorted(out, key=lambda x: -x["t"])[:8]


data = {"at": int(now), "metar": [], "news": [], "err": []}
for name, fn in (("metar", metar), ("news", news)):
    try:
        data[name] = fn()
    except Exception as e:
        data["err"].append(f"{name}: {type(e).__name__}")
json.dump(data, open(sys.argv[1], "w"), ensure_ascii=False)
print(len(data["metar"]), "stations,", len(data["news"]), "headlines", data["err"])
