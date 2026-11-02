# 從 OpenStreetMap 抓鐵路線與車站，做成簡化的底圖 site/basemap.json
# （Artifact 不能載入外部地圖圖磚，所以用自己的鐵路線底圖；AWS 版另外疊 OSM 圖磚）
import json, math, pathlib, urllib.parse, urllib.request

here = pathlib.Path(__file__).parent
UA = {"User-Agent": "share-house-map/1.0 (personal use)"}
data = json.loads((here / "site" / "data.json").read_text(encoding="utf-8"))


def overpass(q):
    req = urllib.request.Request("https://overpass-api.de/api/interpreter",
                                 data=urllib.parse.urlencode({"data": q}).encode(), headers=UA)
    return json.loads(urllib.request.urlopen(req, timeout=300).read())["elements"]


def simplify(pts, tol=0.002):
    out = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) >= tol:
            out.append(p)
    if out[-1] != pts[-1] and len(out) > 1:
        out[-1] = pts[-1]
    return out if len(out) > 1 else None


lines, stations, seen = [], {}, set()
wanted = {r["station"] for r in data if r["station"]} | {"難波", "なんば", "渋谷"}
for city in ("大阪", "東京"):
    pts = [(r["lat"], r["lng"]) for r in data if r["city"] == city and r.get("lat")]
    s, w = min(p[0] for p in pts) - .03, min(p[1] for p in pts) - .03
    n, e = max(p[0] for p in pts) + .03, max(p[1] for p in pts) + .03
    bb = f"{s},{w},{n},{e}"
    for el in overpass(f'[out:json][timeout:240];way["railway"~"^(rail|subway)$"][!"service"]({bb});out geom;'):
        g = [(round(p["lat"], 3), round(p["lon"], 3)) for p in el.get("geometry", [])]
        g = simplify(g) if len(g) >= 2 else None
        if g and tuple(g) not in seen and tuple(g[::-1]) not in seen:  # 複線只留一條
            seen.add(tuple(g))
            lines.append(g)
    for el in overpass(f'[out:json][timeout:120];node["railway"="station"]["name"]({bb});out;'):
        name = el["tags"]["name"]
        if name in wanted and name not in stations:
            stations[name] = (round(el["lat"], 5), round(el["lon"], 5))
    print(city, "lines", len(lines), "stations", len(stations))

(here / "site" / "basemap.json").write_text(
    json.dumps({"lines": lines, "stations": stations}, ensure_ascii=False, separators=(",", ":")),
    encoding="utf-8")
print("basemap.json", (here / "site" / "basemap.json").stat().st_size // 1024, "KB")
