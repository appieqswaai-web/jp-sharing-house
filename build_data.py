# 把 share_houses.csv（加上 enrich.json 的座標與附近店家）轉成網站用的 site/data.json
# 另外產生 artifact.html：資料與底圖直接內嵌，給 Claude Artifact 用
import csv, json, os, pathlib

here = pathlib.Path(__file__).parent
enrich_path = here / "enrich.json"
enrich = json.loads(enrich_path.read_text(encoding="utf-8")) if enrich_path.exists() else {}
rooms_path = here / "rooms.json"  # rooms.py 產生：房間大小、私人衛浴
rooms = json.loads(rooms_path.read_text(encoding="utf-8")) if rooms_path.exists() else {}
rows = []
for r in csv.DictReader(open(here / "share_houses.csv", encoding="utf-8-sig")):
    def num(k):
        try:
            return int(float(r[k]))
        except (ValueError, KeyError):
            return None
    row = {
        "city": r["城市"], "site": r["網站"], "name": r["名稱"],
        "rent": num("月租最低(円)"), "rentText": r["月租文字"],
        "station": r["最近車站"], "walk": num("步行(分)"), "access": r["地點/交通"],
        "target": r["到目標站"], "minutes": num("估計分鐘(估算)"),
        "vacancy": r["空房數"], "url": r["原網站連結"], "img": r["圖片URL"],
        "note": r["備註"], "fetched": r["抓取時間"],
    }
    row.update(enrich.get(r["原網站連結"], {}))
    room = rooms.get(r["原網站連結"])
    if room:
        row.update({"sizeMin": room["sizes"][0] if room["sizes"] else None,
                    "sizeMax": room["sizes"][-1] if room["sizes"] else None,
                    "bath": room["bath"], "bathNote": room["bathNote"]})
    rows.append(row)
site = here / "site"
# 網頁原始檔 index.src.html + 內嵌 Leaflet CSS -> site/index.html
page = (here / "index.src.html").read_text(encoding="utf-8").replace(
    "/*LEAFLET*/", (here / "leaflet.css").read_text(encoding="utf-8"))
# GitHub Actions 會給 VERSION（YYYY.MM.DD.<run number>）；測試站另給 TEST=1。本機建置不顯示版本。
version = os.environ.get("VERSION", "")
page = page.replace("<!--VERSION-->", f'<span id="ver">版本 {version}</span>' if version else "")
page = page.replace("<!--TESTBAR-->", '<div class="testbar">測試站：確認沒問題再合併到 main</div>'
                    if os.environ.get("TEST") else "")
(site / "index.html").write_text(page, encoding="utf-8")
(site / "data.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
print(len(rows), "rows -> site/data.json")

basemap = site / "basemap.json"
if basemap.exists():
    html = page
    inline = ("<script>window.DATA=" + json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
              + ";window.BASEMAP=" + basemap.read_text(encoding="utf-8") + ";</script>\n")
    html = html.replace("<!--INLINE-->", inline)
    # Artifact 外框會自己加 doctype/html/head/body
    for tag in ("<!doctype html>", "<html lang=\"zh-Hant\">", "<head>", "</head>", "<body>", "</body>", "</html>"):
        html = html.replace(tag, "")
    (here / "artifact.html").write_text(html, encoding="utf-8")
    print("artifact.html", (here / "artifact.html").stat().st_size // 1024, "KB")
