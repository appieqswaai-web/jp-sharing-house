# 幫 share_houses.csv 的每間物件補上座標，並查附近的超商／超市
# 產出 enrich.json（以原網站連結為 key），build_data.py 會合併進 data.json
#   座標：Oakhouse 讀物件頁上的經緯度；其他網站讀物件頁上的地址，用國土地理院 API 轉座標；
#         都找不到就用最近車站的座標（OpenStreetMap Nominatim）
#   店家：OpenStreetMap（Overpass）的 shop=convenience / shop=supermarket，算直線距離
import csv, json, threading, concurrent.futures, math, pathlib, re, time, urllib.error, urllib.parse, urllib.request

here = pathlib.Path(__file__).parent
CACHE = here / "geo_cache.json"
UA = {"User-Agent": "share-house-map/1.0 (personal use)"}
PREF = r"(?:東京都|大阪府|京都府|(?:神奈川|埼玉|千葉|兵庫|奈良|和歌山|滋賀|茨城)県)"
ADDR = re.compile(PREF + r"[^\s<>\"'、,（(]{2,40}?(?:\d+(?:[-－丁目番地号の]\d*)*|丁目)")


def get(url, timeout=30):
    req = urllib.request.Request(url, headers={**UA, "User-Agent": "Mozilla/5.0"})
    for wait in (5, 15, 30, None):  # 太快會被回 403，等一下再試
        try:
            return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code not in (403, 429) or wait is None:
                raise
            time.sleep(wait)


def gsi(q):
    js = json.loads(get("https://msearch.gsi.go.jp/address-search/AddressSearch?q=" + urllib.parse.quote(q)))
    if js:
        lng, lat = js[0]["geometry"]["coordinates"]
        return lat, lng


NOM_LOCK = threading.Lock()


def nominatim(q):
    with NOM_LOCK:
        return _nominatim(q)


def _nominatim(q):
    time.sleep(1.1)  # Nominatim 規定每秒最多 1 次
    url = ("https://nominatim.openstreetmap.org/search?format=json&limit=5&countrycodes=jp&q=" + urllib.parse.quote(q))
    js = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read())
    return [(float(x["lat"]), float(x["lon"])) for x in js]


TARGET = {"大阪": (34.6656, 135.5013), "東京": (35.658, 139.7016)}


def near_target(r, p):  # 同名地址／車站可能在別的縣，離難波／澀谷 70 km 以上就不採用
    t = TARGET[r["城市"]]
    return p and math.hypot((p[0] - t[0]) * 111, (p[1] - t[1]) * 91) < 70


def locate(r):
    url, site = r["原網站連結"], r["網站"]
    if not site.startswith(("Borderless", "Homestay")):
        try:
            html = get(url)
            if site == "Oakhouse":
                m = re.search(r"(3[3-6]\.\d{4,})\s*,\s*(13[4-9]\.\d{4,})", html)
                if m and near_target(r, (float(m[1]), float(m[2]))):
                    return float(m[1]), float(m[2]), "物件頁座標"
            text = re.sub(r"<[^>]+>", " ", html)
            for a in ADDR.findall(text):
                if "知事" in a or "免許" in a:
                    continue
                p = gsi(a)
                if near_target(r, p):
                    return p[0], p[1], "物件地址"
        except Exception as e:
            print("  page fail", url, e)
    st = r["最近車站"].strip()
    if st:
        pref = "大阪" if r["城市"] == "大阪" else "東京"
        for q in (f"{st}駅 {pref}", f"{st}駅"):
            p = next((x for x in nominatim(q) if near_target(r, x)), None)
            if p:
                return p[0], p[1], "最近車站（約略）"
    return None


def overpass(bbox):
    s, w, n, e = bbox
    q = f"""[out:json][timeout:180];
(nwr["shop"~"^(convenience|supermarket)$"]({s},{w},{n},{e}););out center tags;"""
    data = urllib.parse.urlencode({"data": q}).encode()
    req = urllib.request.Request("https://overpass-api.de/api/interpreter", data=data, headers=UA)
    js = json.loads(urllib.request.urlopen(req, timeout=240).read())
    out = []
    for el in js["elements"]:
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lng = el.get("lon") or el.get("center", {}).get("lon")
        t = el.get("tags", {})
        if lat:
            out.append((lat, lng, t["shop"], t.get("brand") or t.get("name") or ""))
    return out


def dist(a, b, c, d):
    k = math.pi / 180
    x = (d - b) * k * math.cos((a + c) / 2 * k)
    return 6371000 * math.hypot(x, (c - a) * k)


rows = list(csv.DictReader(open(here / "share_houses.csv", encoding="utf-8-sig")))
cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
todo = [r for r in rows if r["原網站連結"] not in cache]
with concurrent.futures.ThreadPoolExecutor(3) as ex:
    for i, (r, p) in enumerate(zip(todo, ex.map(locate, todo))):
        cache[r["原網站連結"]] = p
        print(i + 1, len(todo), r["名稱"], p, flush=True)
        if i % 20 == 0:
            CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")

shops = []
for city in ("大阪", "東京"):
    pts = [cache[r["原網站連結"]] for r in rows if r["城市"] == city and cache.get(r["原網站連結"])]
    bbox = (min(p[0] for p in pts) - .02, min(p[1] for p in pts) - .02,
            max(p[0] for p in pts) + .02, max(p[1] for p in pts) + .02)
    got = overpass(bbox)
    print(city, "shops", len(got))
    shops += got

result = {}
for r in rows:
    p = cache.get(r["原網站連結"])
    if not p:
        continue
    lat, lng, src = p
    near = {}
    for kind in ("convenience", "supermarket"):
        best = min(((dist(lat, lng, s[0], s[1]), s[3]) for s in shops
                    if s[2] == kind and abs(s[0] - lat) < .02 and abs(s[1] - lng) < .02),
                   default=None)
        near[kind] = {"m": round(best[0]), "name": best[1]} if best else None
    result[r["原網站連結"]] = {"lat": lat, "lng": lng, "geo": src,
                              "conv": near["convenience"], "super": near["supermarket"]}
(here / "enrich.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
print("located", len(result), "of", len(rows))
