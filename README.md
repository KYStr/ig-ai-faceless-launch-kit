# PromptStack (`@promptstack.ai`) — Zero-SaaS Faceless AI Instagram Engine

Complete self-hosted Week-1 launch kit & automated content pipeline (**\$0/mo Canva Pro & Later replacement**).  
Produces and auto-publishes **14 English AI posts/week** (7 Carousels + 7 Faceless Reels).

## Architecture (Self-Hosted Workflow)

```text
[Viral Hooks CSV]
   ├──> render_carousels.py ──> 35x 1080x1350 PNG slides  (replaces Canva Pro)
   └──> render_reels.py     ──>  7x 1080x1920 MP4 Reels   (replaces Canva/CapCut Pro)
            │
            ▼
  04_later_schedule_week1.csv
            │
            ▼
  ig_autopublisher.py + GitHub Actions Cron (09:00 & 18:00 EST)
            │
            ▼
  Official Meta Instagram Graph API (replaces Later for $0/mo!)
```

## Directory Structure

| File / Folder | Purpose |
| :--- | :--- |
| `01_account_blueprint.md` | Brand identity, handles, SEO bio, contact-blocking checklist & 2026–2027 Meta compliance |
| `02_week1_14_posts_master.md` | ViralFindr + LLM cloning SOP & all **14 Week-1 posts** |
| `03_canva_bulk_create_carousels.csv` | Structured Carousel source data (works in both `render_carousels.py` and Canva) |
| `03_canva_bulk_create_reels.csv` | Structured Reels source data (works in both `render_reels.py` and Canva) |
| `04_later_schedule_week1.csv` | 14-slot US EST schedule consumed directly by `ig_autopublisher.py` |
| `05_monetization_and_media_kit.md` | Recurring AI SaaS affiliates, \$500–\$2,000+ Media Kit & brand pitch scripts |
| `06_week1_lead_magnet_notion_vault.md` | Free 50+ AI Leverage Stack lead magnet (paste into Notion for Bio & DM funnel) |
| `07_self_hosted_workflow_setup.md` | Step-by-step manual IG signup + official Meta Graph API token & GitHub Actions setup |
| `render_carousels.py` | Batch-renders all Carousels into `visuals/rendered_carousels/` |
| `render_reels.py` | Batch-renders all Faceless Reels into `visuals/reels/*.mp4` (H.264/AAC, 1080×1920) |
| `ig_autopublisher.py` | Official Meta Graph API auto-publisher (Carousels + Reels + First-Comment Hashtags) |
| `.github/workflows/daily_ig_publish.yml` | Free cloud cron running twice daily at 09:00 & 18:00 EST |
| `.env.example` | Environment variable template (`IG_USER_ID`, `IG_ACCESS_TOKEN`, `PUBLIC_MEDIA_BASE_URL`) |
