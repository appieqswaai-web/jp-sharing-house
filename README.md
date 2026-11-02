# 日本 Share House 通勤圈

大阪（到難波）／東京（到澀谷）的 share house 清單與地圖，可篩選月租、通勤時間、附近超商／超市、房間大小（㎡）、私人衛浴。

線上版：https://dgxl9sp0gey5m.cloudfront.net （S3 + CloudFront，CloudFormation stack `share-house-site`，東京區）

## 檔案

| 檔案 | 用途 |
|---|---|
| `share_houses.csv` | 主資料（爬蟲產出） |
| `enrich.py` → `enrich.json` | 座標、最近超商／超市（國土地理院 API、OpenStreetMap） |
| `rooms.py` → `rooms.json` | 房間大小、私人衛浴（重抓物件頁，快取在 `pages/`，不進 git） |
| `basemap.py` → `site/basemap.json` | 鐵路線底圖（Artifact 版用） |
| `build_data.py` | 合併成 `site/data.json`、`site/index.html`（和 `artifact.html`） |
| `index.src.html`, `leaflet.css` | 網頁原始檔 |
| `template.yaml` | S3 + CloudFront 的 CloudFormation |
| `deploy.bat` | 一鍵部署（需要 `aws login --profile Peter`） |

## 更新流程

**自動部署（平常用這個）**：push 到 `main` → GitHub Actions（`.github/workflows/deploy.yml`）跑 `build_data.py`、上傳 S3、清 CloudFront 快取，約 30 秒上線。頁尾會顯示版本「台灣日期.執行編號」，例如 `2026.11.02.3`。

1. 新的 `share_houses.csv` 放進來，需要的話在 PC 上跑 `py enrich.py`、`py rooms.py`
2. commit + push 到 `main`

GitHub 用 OIDC 換 AWS 臨時權限（角色 `github-sharehouse-deploy`，只信任這個 repo 的 main），repo 裡不存任何金鑰。角色第一次要在 PC 上跑 `deploy\setup_role.bat` 建立（`deploy/github-deploy-role.yaml`）。

**手動部署（備用）**：PC 上 `aws login --profile Peter` 後跑 `deploy.bat`（手動部署的頁面沒有版本號）。
