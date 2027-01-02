# Agent 接手交接文件（`KYStr/ig-ai-faceless-launch-kit`）

> 本文件專為**下一位接手此專案的 AI Agent** 撰寫。  
> 凡是 GitHub 倉庫內已經寫清楚的規格、規則、設定與程式碼，本文件**只給路徑請你直接去讀，不重複貼內容**；本文件重點在於**全專案地圖、雲端資產位址、Secrets 清單、目前庫存水位與已知待辦（Backlog）**。

---

## 1. 專案定位與 4 頻道 / 12 產線總覽

本專案是一個「零 SaaS 訂閱（取代 Canva Pro / Later / CapCut）」的 **4 帳號 × 12 產線自動化 Instagram 內容工廠**，所有生成、渲染、倉儲與自動發文皆運行於 **GitHub Actions + GitHub Releases + GitHub Pages**。

目前 `monitor/snapshot.json`（快照時間 `2026-12-21T05:56:04Z`）之 4 頻道與 12 產線對應如下：

| 頻道 ID / IG Handle | 主題定位 | 產線 ID | 類型 | 庫存 (`in_vault`) | 已發 (`published`) | 水位 (`waterline` / `max_cap`) |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: |
| `01_agentkystr` (`@agentkystr`) | AI 工具與即時新聞 | `ag_gq_reels` | Reel（工具/GlossQuote） | 39 | 8 | 50 / 100 |
| `01_agentkystr` (`@agentkystr`) | AI 工具與即時新聞 | `ag_ai_reels` | Reel（AI 教學/工作流） | 41 | 7 | 50 / 100 |
| `01_agentkystr` (`@agentkystr`) | AI 工具與即時新聞 | `ag_ppt` | PPT 輪播圖文（常青） | 45 | 5 | 50 / 100 |
| `01_agentkystr` (`@agentkystr`) | AI 工具與即時新聞 | `ag_news_ppt` | PPT 輪播（即時新聞） | 0 | 5 | 2 / 10 |
| `01_agentkystr` (`@agentkystr`) | AI 工具與即時新聞 | `ag_news_reels` | Reel（即時新聞） | 0 | 4 | 2 / 10 |
| `02_capitalmemo` (`@capitalmemo`) | 美國理財行動備忘錄 | `fin_ppt` | PPT 輪播（私人銀行 Memo 風） | 21 | 0 | 24 / 50 |
| `02_capitalmemo` (`@capitalmemo`) | 美國理財行動備忘錄 | `fin_reels` | Reel（預留，低頻） | 0 | 0 | 3 / 10 |
| `03_biomechlab` (`@biomechlab`) | 健康健身動作解剖科學 | `hlt_ppt` | PPT 輪播 | 21 | 0 | 30 / 60 |
| `03_biomechlab` (`@biomechlab`) | 健康健身動作解剖科學 | `hlt_biomech` | Reel（解剖動態圖解） | 41 | 0 | 45 / 100 |
| `04_securepatterns` (`@securepatterns`) | 情感關係與深夜說故事 | `rel_ppt` | PPT 輪播 | 21 | 0 | 30 / 60 |
| `04_securepatterns` (`@securepatterns`) | 情感關係與深夜說故事 | `rel_advice` | Reel（情感建議） | 31 | 0 | 40 / 100 |
| `04_securepatterns` (`@securepatterns`) | 情感關係與深夜說故事 | `rel_story` | Reel（深夜故事／雙人對話） | 30 | 0 | 40 / 100 |

---

## 2. GitHub 既有檔案必讀索引（請直接讀取，不在此重複）

請按順序閱讀以下倉庫內檔案，即可掌握 90% 的實作細節：

### A. 架構與初始規格
- [README.md](README.md) — 原始 `@agentkystr` Week-1 架構與檔案總覽
- [01_account_blueprint.md](01_account_blueprint.md) — 帳號人設、Bio、合規邊界
- [07_self_hosted_workflow_setup.md](07_self_hosted_workflow_setup.md) — Meta Graph API 申請與自架流程

### B. 視覺鐵殼（Iron Shell V4.0）、導演規則與廣播級渲染器
- [studio/DIRECTOR_RULES.md](studio/DIRECTOR_RULES.md) — `gpt-6.2-sol` / `gpt-6.3-astra` 必須遵守的創意自由與版面紅線
- [studio/shell_v40.py](studio/shell_v40.py) — V4.0 Iron Shell（`880x772` 安全區 `#creative-stage`、零換行跳動 Whisper 字幕）
- [studio/compositor.py](studio/compositor.py) — V3.1 廣播級渲染器（30fps、12Mbps H.264 High@4.1、bt709、-14 LUFS 音訊標準化、自動化 QA gate）
- [studio/stage_v31.py](studio/stage_v31.py) — 舊版舞台與遷移參考

### C. 配音與節奏引擎（Fish Audio `s3-pro` + Whisper）
- [studio/voice_engine.py](studio/voice_engine.py) — **所有頻道的 Fish Audio Voice ID、語速、`VOICE_PROFILES`、`STORY_ARC_TONES` 與 `enhance_storytelling_pacing()` 都在這裡**（頻道 #1 Ethan `536d3a5e...`、#2 `b1b4f30b...`、#3 justyap `a66157c8...`、#4 Naomi `cbc3add1...` + 男聲 `b1b4f30b...`）。

### D. 產線生成器（Producers）
- [studio/batch_astra_factory.py](studio/batch_astra_factory.py) — `gpt-6.3-astra` OpenAI Batch API 工廠（負責頻道 #2–#4 共 160 筆資產：60 套 PPT + 100 支 Reels）
- [studio/news_producer.py](studio/news_producer.py) — 即時 AI 新聞（強制抓真實新聞圖/來源，產出 Carousel + Reel）
- [studio/vault_producer.py](studio/vault_producer.py) / [studio/carousel_vault_producer.py](studio/carousel_vault_producer.py) / [studio/autopilot_factory.py](studio/autopilot_factory.py) — 頻道 #1 常青 Reels 與輪播批次生產腳本
- [studio/finance_memo_producer.py](studio/finance_memo_producer.py) / [studio/finance_batch_producer.py](studio/finance_batch_producer.py) / [studio/finance_facts.json](studio/finance_facts.json) — 頻道 #2 理財 Memo 單支與矩陣、2027 查證數據庫
- [studio/health_pheasyque_producer.py](studio/health_pheasyque_producer.py) / [studio/relationship_psych_producer.py](studio/relationship_psych_producer.py) — 頻道 #3、#4 專用腳本

### E. 發佈、水位補貨與即時調度
- [studio/vault_autopublisher.py](studio/vault_autopublisher.py) — 每日自動發文核心（內含關鍵的 `sanitize_ig_caption()` 安全濾網）
- [studio/instant_dispatcher.py](studio/instant_dispatcher.py) — 控制台「一鍵即時發佈 / 補貨」調度器
- [studio/waterline_keeper.py](studio/waterline_keeper.py) — 依水位線自動補貨腳本
- [studio/waterlines_config.json](studio/waterlines_config.json) — 12 條產線的水位（`waterline`）、上限（`max_cap`）與預算上限（`$15/day`、`$200/mo`）

### F. 狀態檔與即時監控台
- [studio/batch_astra_state.json](studio/batch_astra_state.json) — 160 筆 Astra 批次狀態（Phase 1 & 2 已完成）
- [studio/vault_publish_state.json](studio/vault_publish_state.json) — 頻道 #1 已發佈紀錄
- [studio/multi_channel_publish_state.json](studio/multi_channel_publish_state.json) — 頻道 #2–#4 統一已發佈紀錄
- [studio/build_monitor_snapshot.py](studio/build_monitor_snapshot.py) & `monitor/`（`index.html`, `app.js`, `styles.css`, `snapshot.json`）— GitHub Pages 監控台前端與快照產生器

### G. GitHub Actions Workflows（`.github/workflows/` 共 18 支）
請直接檢視 `.github/workflows/` 目錄，核心幾支為：
- 排程自動發文：`ig_slot1_gq_reel.yml`、`ig_slot2_ppt_carousel.yml`、`ig_slot3_ai_reel.yml`、`ig_slot4_news_carousel.yml`、`ig_slot5_news_reel.yml`、`vault_daily_3plus2.yml`、`daily_ig_publish.yml`
- 手動 / 即時觸發：`manual_publish_dispatch.yml`、`verify_ig_connection.yml`、`manual_ig_test.yml`
- 批次生產與渲染：`astra_batch_orchestrator.yml`、`astra_render_farm.yml`、`vault_prep.yml`、`vault_render_farm.yml`、`waterline_keeper.yml`、`v2_content_factory.yml`
- 監控快照更新：`update_monitor_snapshot.yml`

---

## 3. 雲端資產與發佈位址地圖

- **Live 監控控制台（GitHub Pages）**：`https://kystr.github.io/ig-ai-faceless-launch-kit/monitor/`
- **GitHub 分支**：
  - `main`：主程式碼、workflows、state JSON 與 `monitor/`
  - `carousels-vault-50`：頻道 #1 輪播圖庫存分支
- **GitHub Releases（大型媒體與渲染包託管處）**：
  - `astra-rendered-mp4s` — 頻道 #2–#4 完成渲染的 MP4
  - `astra-render-queue` — 頻道 #2–#4 待渲染 `.zip` 包
  - `astra-stockpile-v1` — Astra 批次產出的 60 套 PPT 與靜態資產
  - `daily-news-media` — 每日即時新聞圖文與影片（注意：`app.js` 與 `build_monitor_snapshot.py` 曾從舊名 `daily-news-assets` 修正為 `daily-news-media`）
  - `vault-rendered-mp4s` — 頻道 #1 完成渲染的 MP4
  - `vault-render-queue` — 頻道 #1 待渲染 `.zip` 包
- **Google Drive 與 GitHub 的邊界**：
  - **正式生產、自動補貨與自動發文 100% 依賴 GitHub**，完全不依賴 Google Drive。
  - Google Drive 僅作為歷史備份與人工審片資料夾（專案資料夾 ID：`1E_Fz2LwN5RR-28qrv9d23ChuT2qIOjMK`，目前 Drive 總使用量已清理降至 `40.9 GB`）。

---

## 4. GitHub Actions Secrets 清單（僅列名稱，值請勿寫入 repo）

跨 18 支 workflow 使用到的 Secrets 如下（請在 GitHub Repo Settings -> Secrets and variables -> Actions 確認）：
- `OPENAI_API_KEY` — 文案/創意/HTML 舞台生成（`gpt-6.3-astra` / `gpt-6.2-sol`）及 Whisper 字幕對齊
- `FISH_API_KEY` — Fish Audio `s3-pro` TTS 語音合成
- `PEXELS_API_KEY` — `v2_content_factory.yml` 素材搜尋
- `IG_USER_ID` — Meta Instagram Graph API 商業帳號 ID
- `IG_ACCESS_TOKEN` — Meta Graph API 長期存取權杖
- `PUBLIC_MEDIA_BASE_URL` — `daily_ig_publish.yml` / `glossquote_bonus_publish.yml` / `manual_ig_test.yml` 使用的公開媒體基底網址
- `GITHUB_TOKEN` — GitHub Actions 內建權杖（操作 Releases 與推回 state JSON）

---

## 5. 近期關鍵修復與已知待辦（Backlog）

### 已完成修復（不可回退）
1. **Meta 資安誤判防護（Commit `9571713`）**：曾因 Ollama 離線教學貼文文案內含 `https://github.com/ollama/ollama` 與「離線下載」字眼遭 IG 誤判為惡意軟體移除。已在 `studio/vault_autopublisher.py` 加入 `sanitize_ig_caption()` 發文前強制剝除 `http(s)://` 與 `github.com/...` 原始網址，並同步更新 `news_producer.py` 與 `autopilot_factory.py` 的提示詞禁止塞入 URL。
2. **新聞 Release 名稱修復（Commit `0b1ec81`）**：`monitor/app.js` 與 `studio/build_monitor_snapshot.py` 統一指向 `daily-news-media`。

### 已知待處理項目（P0 / P1）
- **P0 — `REL_STY_016` 補渲染**：`astra-rendered-mp4s` 目前為 99/100 支，`REL_STY_016` 在 Frame-0 渲染失敗，需重跑補齊。
- **P0 — PPT 內部編號外露清理**：審核曾發現 `HLT_PPT_017`、`REL_PPT_018` 等頂部 header 意外印出內部 ID，批次產出前應加自動檢查擋掉內部編號。
- **P0 — `news_producer.py` 細節修復**：確認新聞輪播 caption 一併上傳至 `daily-news-media`、修正新聞背景未模糊與右上角反光問題、避免拼寫成 `Open AI`（應為 `OpenAI`）。
- **P1 — 內容合規與轉換強化**：`FIN_PPT` 補齊具體金額試算對比與明確留言 CTA；`REL_ADV` 補齊心理教育免責聲明。
- **P1 — 頻道 #1 舊產線升級**：將早期 `gpt-6.2-sol` 舊庫存畫面逐步升級為 `gpt-6.3-astra` 視覺品質（保留原配音）。

---

## 6. 給接手 Agent 的操作守則

1. **Git 同步**：每次修改或推播 `main` 前，務必先執行 `git pull --rebase origin main`，避免與 GitHub Actions 自動提交的 `snapshot.json` / `*_state.json` 衝突。
2. **嚴禁把大檔案或金鑰推入 Git**：MP4 與 `.zip` 一律透過 `gh release upload` 放到對應 Release；任何 `.env` 或 API Key 絕不可進 commit。
3. **發文安全紅線**：所有發往 IG 的文案必須經過 `sanitize_ig_caption()`，不得包含任何 `http(s)://` 連結或易觸發 Meta 資安誤判的下載指令。
4. **改動驗證**：修改產線或渲染腳本後，先跑單支 sample 並以實機視覺抽檢 Frame 0 與中後段關鍵幀，確認無超框、無字幕跳行後再批量派發至 Render Farm。
