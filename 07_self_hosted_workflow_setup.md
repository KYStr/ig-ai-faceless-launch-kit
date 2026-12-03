# 自建零訂閱費工作流部署指南（取代 Canva Pro ＋ Later）

> **架構理念：** 原文提到的 ViralFindr、Canva AI、Later 只是工具，我們只要交付給 Instagram 的**最終內容品質與節奏相同（每日 2 篇高品質輪播／Reels）**，中間的「批量出圖 → 批量轉影片 → 自動排程發佈」全都可以用我們自己寫的免費開源腳本跑完。

---

## 1. 為什麼 IG 帳號必須由你本人註冊？（＋ 5 分鐘乾淨起號法）

- **平台風控與合規：** Instagram 註冊需通過真人信箱／簡訊驗證與防機器人驗證（CAPTCHA／裝置指紋），而且若從雲端機房 IP 註冊，新號幾乎 100% 會被 Meta 立即限流或封鎖，直接毀掉自然觸及。
- **最佳起號步驟（用你自己的手機 + 家裡 Wi-Fi / 4G）：**
  1. 先申請一個全新的 Gmail（專供此帳號使用，**不綁定個人手機號碼與常用 FB**）。
  2. 在手機 IG App 註冊新帳號 → 註冊流程中跳過「同步通訊錄」與「連結朋友」。
  3. 立即到 *設定 → 帳號類型與工具 → 切換為專業帳號（創作者／商業）*。
  4. 到網頁版 `instagram.com` → *編輯個人檔案* → 取消勾選「在個人檔案上顯示類似帳號推薦」。
  5. 上傳 `visuals/brand_avatar.jpg` 與 `01_account_blueprint.md` 中的英文 Bio。

---

## 2. 取得官方 Instagram Graph API 權杖（完全免費，取代 Later）

我們自建的 `ig_autopublisher.py` 走的是 **Meta 官方合法 API**，不會被當外掛封號：

1. 建立一個空的 Facebook 粉專（例如 `PromptStack Media`，設不公開給熟人也沒關係），在 IG 設定中將你的專業 IG 帳號連結到此粉專。
2. 前往 [Meta for Developers](https://developers.facebook.com/) → 建立一個新 App（類型選 **Business / 商業**）→ 新增 **Instagram Graph API** 產品。
3. 在 Graph API Explorer 勾選權限：
   - `instagram_basic`
   - `instagram_content_publish`
   - `instagram_manage_comments`（用來自動補發首則留言標籤！）
   - `pages_show_list`、`pages_read_engagement`
4. 取得 `IG_USER_ID`（透過 `GET /me/accounts?fields=instagram_business_account`）與 **60 天長期 Token**（可在 Access Token Debugger 一鍵延長）。
5. 複製 `.env.example` 為 `.env`，填入：
   - `IG_USER_ID`
   - `IG_ACCESS_TOKEN`
   - `PUBLIC_MEDIA_BASE_URL`（Meta API 發佈時需要公開 HTTPS 連結抓圖／影片，最省錢方案是把本資料夾 push 到 GitHub 公開素材庫，或放 Cloudflare R2 免費方案！）

---

## 3. 本機一鍵批量產出 ＋ 自動發佈流程

整個自建系統取代了 Canva Pro（\$144/年）與 Later（\$300/年）：

```bash
# 1. 一鍵渲染首週全部 7 篇輪播（35 張 1080×1350 PNG）
python3 render_carousels.py

# 2. 一鍵渲染首週全部 7 支不露臉 Reels（7 支 1080×1920 MP4，含動態字幕＋極簡電音底噪）
python3 render_reels.py

# 3. 發佈前先用 Dry-Run 檢查排程與檔案是否齊全
python3 ig_autopublisher.py --dry-run

# 4. 單篇手動測試發佈（例如先發 P01）
python3 ig_autopublisher.py --post-id P01
```

### 啟動「真正撒手不管」的雲端定時排程（GitHub Actions，免費）
1. 把整個 `ig-ai-faceless-launch-kit/` 推上 GitHub repo。
2. 到該 repo 的 *Settings → Secrets and variables → Actions* 新增 3 個 Secret：
   - `IG_USER_ID`
   - `IG_ACCESS_TOKEN`
   - `PUBLIC_MEDIA_BASE_URL`
3. `.github/workflows/daily_ig_publish.yml` 已設定好每天 **美東 09:00 與 18:00** 自動執行 `ig_autopublisher.py`，發完還會自動把 `published_state.json` 寫回 repo，絕不重複發佈！
