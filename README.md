# 日本 Share House 通勤圈

大阪（到難波）／東京（到澀谷）的 share house 清單與地圖，可篩選月租、通勤時間、附近超商／超市、房間大小（㎡）、私人衛浴。

線上版（GitHub Pages）：https://appieqswaai-web.github.io/jp-sharing-house/ ，測試站：https://appieqswaai-web.github.io/jp-sharing-house/test/

舊版（AWS，S3 + CloudFront，stack `share-house-site`）：https://dgxl9sp0gey5m.cloudfront.net

## 自動部署

`.github/workflows/pages.yml`：推到 `dev`（或 `claude/*`）→ 測試站 `/test/`；合併到 `main` → 正式站。頁面標題旁顯示版本 `YYYY.MM.DD.<run number>`。資料改了只要更新 `share_houses.csv`／`rooms.json`／`enrich.json` 再推上去，網站會自己重建。

## 檔案

| 檔案 | 用途 |
|---|---|
| `share_houses.csv` | 主資料（爬蟲產出） |
| `enrich.py` → `enrich.json` | 座標、最近超商／超市（國土地理院 API、OpenStreetMap） |
| `rooms.py` → `rooms.json` | 房間大小、私人衛浴（網頁上的「房間內衛浴」篩選：有／每間都有／沒有／不確定）（重抓物件頁，快取在 `pages/`，不進 git） |
| `basemap.py` → `site/basemap.json` | 鐵路線底圖（Artifact 版用） |
| `build_data.py` | 合併成 `site/data.json`、`site/index.html`（和 `artifact.html`） |
| `index.src.html`, `leaflet.css` | 網頁原始檔 |
| `template.yaml` | S3 + CloudFront 的 CloudFormation |
| `deploy.bat` | 一鍵部署（需要 `aws login --profile Peter`） |

## 更新流程（Windows）

1. 新的 `share_houses.csv` 放進來
2. 需要的話跑 `py enrich.py`、`py rooms.py`
3. 跑 `deploy.bat`
