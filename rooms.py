# 重新到各物件頁抓「房間大小」和「有沒有私人衛浴」，產出 rooms.json（以原網站連結為 key）
#   大小：ひつじ＝目前可入住的個室（LOW～HIGH）；Social Apartment＝列出的空房；
#         Oakhouse、Borderless＝頁面上所有個室；寄宿家庭沒有資料
#   私人衛浴：Oakhouse 看每間房的設備標籤（シャワー／トイレ／バス）；
#            其他網站看物件介紹文字，例如「全室にトイレ・シャワー付き」「3点ユニット完備」
import concurrent.futures, csv, hashlib, html, json, pathlib, re, time, urllib.error, urllib.request

here = pathlib.Path(__file__).parent
OUT = here / "rooms.json"
PAGES = here / "pages"  # 物件頁快取，改判斷規則時不用重抓
PAGES.mkdir(exist_ok=True)


def get(url):
    f = PAGES / (hashlib.md5(url.encode()).hexdigest() + ".html")
    if f.exists():
        return f.read_text(encoding="utf-8")
    page = fetch(url)
    f.write_text(page, encoding="utf-8")
    time.sleep(1)
    return page


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    for wait in (5, 15, 30, None):  # 太快會被回 403，等一下再試
        try:
            return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code not in (403, 429) or wait is None:
                raise
            time.sleep(wait)


BATH = r"(?:シャワー(?:ブース|ルーム)?|トイレ|ユニットバス|バス・?トイレ|浴室|風呂|3点ユニット|三点ユニット|バスルーム)"
GAP = r"[^。\n！!？、〉〈《》【】]{0,12}?"
ALL = re.compile(r"(?:全室|全部屋|全居室|各個室|各部屋|各室|各居室|全ての(?:個室|部屋)|個室全て|すべての(?:個室|部屋))" + GAP + BATH)
SOME = re.compile(r"(?:一部の?(?:個室|部屋|お部屋)|(?:個室|部屋|居室|お部屋)(?:内|に|には)|専用の?)" + GAP + BATH
                  + r"|" + BATH + r"[^。\n]{0,8}?付き?の?(?:個室|部屋|お部屋|居室)"
                  + r"|ensuite|private (?:bath|toilet|shower)", re.I)
# 「女性専用シャワー」「全室個室・浴室リフォーム」「シャワー付き洗面台」這類不算
NOT = re.compile(r"(?:女性|男性|男女|女子)(?:専用|用)|全室個室|シャワー付き?洗面|共用|共有")


def bath_from_text(text):
    for rx, label in ((ALL, "全室有"), (SOME, "部分房間有")):
        for m in rx.finditer(text):
            if NOT.search(text[max(0, m.start() - 8):m.end()]):
                continue
            ctx = text[max(0, m.start() - 15):m.end() + 15].replace("\n", " ")
            return label, ctx.strip()
    return "共用", ""


def scrape(r):
    url, site = r["原網站連結"], r["網站"]
    if site.startswith("Homestay"):
        return {"sizes": [], "bath": "未知", "bathNote": "寄宿家庭頁面沒有寫"}
    page = get(url)
    # 只看畫面上的文字：<script> 裡有運營公司介紹、其他物件的資料，會誤判
    text = html.unescape(re.sub(r"<[^>]+>", "\n", re.sub(r"<script.*?</script>", "", page, flags=re.S)))
    text = text.split("特徴の似ている")[0]  # ひつじ：這之後是推薦的其他物件
    text = re.sub(r"[ \t　]+", " ", text)
    if site == "ひつじ不動産":
        sizes = re.findall(r'table__size__\w+">([\d.]+)', page)
    elif site == "Oakhouse":
        sizes = re.findall(r"広さ</strong>\s*([\d.]+)\s*㎡", page)
    elif site == "Social Apartment":
        sizes = re.findall(r'room-detail">([\d.]+)\s*㎡', page)
    else:
        sizes = re.findall(r"(?<![\d.])(\d{1,2}(?:\.\d+)?)\s*(?:㎡|m²|m2)", text)
    sizes = sorted(float(s) for s in sizes if 3 <= float(s) <= 60)
    if site == "Oakhouse":
        rooms = re.findall(r'p-room__caset__facilities">(.*?)</ul>', page, re.S)
        tags = [{re.sub(r"<[^>]+>|\s+", "", li) for li in re.findall(r"<li[^>]*>(.*?)</li>", ul, re.S)} for ul in rooms]
        with_bath = sum(1 for t in tags if t & {"シャワー", "トイレ", "バス"})
        if rooms and with_bath == len(rooms):
            return {"sizes": sizes, "bath": "全室有", "bathNote": "每間房的設備都有シャワー／トイレ／バス"}
        if with_bath:
            return {"sizes": sizes, "bath": "部分房間有", "bathNote": f"約 {max(1, round(100 * with_bath / len(rooms)))}% 的房間設備有シャワー／トイレ／バス"}
    bath, note = bath_from_text(text)
    return {"sizes": sizes, "bath": bath, "bathNote": note}


rows = list(csv.DictReader(open(here / "share_houses.csv", encoding="utf-8-sig")))
done = {}
todo = rows


def safe(r):
    try:
        return scrape(r)
    except Exception as e:
        print("  fail", r["原網站連結"], e, flush=True)


with concurrent.futures.ThreadPoolExecutor(2) as ex:
    for i, (r, res) in enumerate(zip(todo, ex.map(safe, todo))):
        if res:
            done[r["原網站連結"]] = res
        print(i + 1, len(todo), r["名稱"], res and (res["sizes"][:1] + res["sizes"][-1:], res["bath"]), flush=True)
        if i % 20 == 0:
            OUT.write_text(json.dumps(done, ensure_ascii=False), encoding="utf-8")
OUT.write_text(json.dumps(done, ensure_ascii=False), encoding="utf-8")
print("done", len(done), "of", len(rows))
