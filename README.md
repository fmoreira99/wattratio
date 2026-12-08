# WattRatio — Bilingual Home Energy Calculators, SEO Hub & Automated Video Studio

Live site: **https://fmoreira99.github.io/wattratio/** (EN `/en/` & ES `/es/`)

## Architecture

- **`web/`** — Static Astro 5 bilingual site (25 pages, 6 interactive physics-based calculators in EN & ES, 18 Amazon Associates product categories, `sitemap.xml`, `robots.txt`, `ads.txt`, `SoftwareApplication` + `FAQPage` JSON-LD, and full AdSense/Amazon legal pages). Automatically builds and deploys to GitHub Pages on every push to `main` via `.github/workflows/deploy-pages.yml`.
- **`video-factory/`** — 100% local, zero-cost Python motion-graphics studio (`edge-tts` + `faster-whisper` fallback + Pillow + FFmpeg) producing 1080×1920 9:16 vertical videos with synced word-level captions, royalty-free procedural audio beds, cover thumbnails, SEO copy with Amazon disclosures, and a modular publisher (`DifusionAPIPublisher`, `YouTubeDataAPIPublisher`, `MetaGraphAPIPublisher`).

## Quick Activation (Plug In Your IDs)

1. **Amazon Associates & Adsterra / AdSense (`web/src/config/monetization.json`):**
   - Replace `amazonTags` (`us`, `uk`, `es`, `mx`) and set `"configured": true`.
   - Set `"provider": "adsterra"` (paste script URL) or `"adsense"` (paste `ca-pub-...` + slot IDs once on a custom `.com`).
   - Add `ga4Id`, `gscVerification`, `bingVerification`, and `indexNowKey` under `siteMeta`.
   - Push to `main` → GitHub Actions redeploys automatically in ~30 seconds.

2. **Video Auto-Publishing (`video-factory/.env`):**
   - Copy `video-factory/.env.example` to `video-factory/.env` and fill in `DIFUSION_API_URL`, `DIFUSION_API_KEY`, `YOUTUBE_CHANNEL_ID`, `FACEBOOK_PAGE_ID_EN`, and `FACEBOOK_PAGE_ID_ES`.
   - Render & publish:
     ```powershell
     cd video-factory
     python run_pipeline.py --all --publish
     ```
   - Optional daily schedule on Windows:
     ```powershell
     powershell -ExecutionPolicy Bypass -File .\schedule_daily.ps1 -Install
     ```
