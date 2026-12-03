# 日本 Share House 通勤圈

大阪（到難波）／東京（到澀谷）的 share house 清單與地圖，可篩選月租、通勤時間、附近超商／超市、房間大小（㎡）、私人衛浴。

線上版（GitHub Pages）：https://appieqswaai-web.github.io/jp-sharing-house/

舊版（AWS，S3 + CloudFront，stack `share-house-site`）：https://dgxl9sp0gey5m.cloudfront.net

## 自動部署

`.github/workflows/pages.yml`：沒有測試站：推到 `main` 就直接更新正式站。頁面標題旁顯示版本 `YYYY.MM.DD.<run number>`。資料改了只要更新 `share_houses.csv`／`rooms.json`／`enrich.json` 再推上去，網站會自己重建。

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

## 給 agent（Claude、Codex）：開工前先讀這段

> 2026-11-14 更新。Peter 只用手機，不要請他在電腦上操作；用繁體中文回報。
> 完整工作流說明在 Google Drive「AI共享資料夾/AI工作流說明」（README、01 AWS、02 Drive 與電腦、03 GitHub 與交辦、04 上線問題檢討、05 自動測試、問題紀錄）。

### 目前狀態

- 線上版（AWS）還是 **2026-10-13 的版本**，沒有房間大小（㎡）和私人衛浴的篩選。新版已經在 `site/` 和 Artifact 預覽裡，`deploy.bat` 會把它一起放上去，**要等 Peter 說「上 AWS」才部署**。
- **沒有自動部署、沒有測試站**。部署要在 Peter 的電腦跑 `deploy.bat`，需要 `aws login --profile Peter`（跨裝置登入：連結給 Peter 用手機開，授權碼貼回聊天）。
- 手動部署的頁面不顯示版本號（Peter 的規則：只有自動部署的頁面顯示）。

### 已知問題（目前還沒開成 GitHub issue）

| 問題 | 說明 |
|---|---|
| 線上版落後 | AWS 上是 10-13 版，少了房間大小與私人衛浴篩選 |
| 房間大小資料不完整 | 473 筆裡有 407 筆有㎡；Homestay 類型全部沒有 |
| 圖片是外連 | 物件照片直接連到原網站，對方改網址或擋外連時圖片會消失 |
| 資料更新靠手動 | 新的 `share_houses.csv` 要在電腦上重抓再放進來 |

發現新問題就**自己開 issue**（現象、重現步驟、環境、根因、修法 PR、預防措施），修正 PR 寫 `Fixes #N`。開工前先查：`gh api -X GET search/issues -f q='repo:appieqswaai-web/jp-sharing-house is:issue is:open'`

### 自動測試（規劃中，等 Peter 說「開始」）

- 最小版：GitHub Actions 在每個 PR 跑 `build_data.py`，檢查 `site/data.json` 筆數沒有變少、每筆都有座標，`site/index.html` 建得出來。不需要 AWS 權限。
- 之後可選：改成 GitHub Actions 自動部署（OIDC，同 learning-language 的做法，需要新增一個 IAM 角色，要 Peter 同意 CloudFormation），再加部署後打開網址檢查。
- 架構與 learning-language 相同，詳見 Drive「05_自動測試架構.md」。

### 可以交辦給其他 agent 的事項

都要先等 Peter 說「開始」：

| 事項 | 範圍 | 注意 |
|---|---|---|
| 把新版（房間大小、私人衛浴）部署上 AWS | `deploy.bat` | 要 Peter 說「上 AWS」，需要 AWS 登入 |
| 加 PR 檢查（建置＋資料筆數檢查） | `.github/workflows/`、新檢查腳本 | 不需要 AWS |
| 補 Homestay 和缺漏的房間大小 | `rooms.py`、`rooms.json` | 會重抓物件頁，放慢速度、不要硬爬 |
| 把上面的已知問題開成 GitHub issue | GitHub Issues | 只記錄，不改程式 |

### 交辦格式（複製後填空）

```markdown
## 目標
（一句話：要達成什麼，給誰用）

## Repo / 分支
- repo：appieqswaai-web/jp-sharing-house
- 從 `main` 開新分支，完成後開 PR（不要直接推 main）

## 相關 issue
- #

## 要改的範圍
- 只改：

## 驗收條件
- [ ] `py build_data.py` 成功
- [ ] `site/data.json` 筆數和改之前一樣或更多
- [ ] 在瀏覽器打開 `site/index.html`，篩選與地圖正常
- [ ] （功能本身的具體條件）

## 不可動的東西
- 不改 `template.yaml`（CloudFormation），不直接部署
- 不寫入任何金鑰、密碼、token、個資
- `pages/` 快取不進 git

## 回報
- PR 連結、改了哪些檔、怎麼驗證的、沒測到什麼
```
