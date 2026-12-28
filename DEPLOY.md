# Free Deployment Guide for AASTU Thrifts

You can deploy the entire **AASTU Thrifts** stack for **\$0/month** using free tiers:

| Component | Recommended Free Host | Notes |
| --- | --- | --- |
| **PostgreSQL Database** | **Neon** (`neon.tech`) or **Supabase** | Permanent free Postgres (Render's free Postgres expires after 30 days) |
| **Product Images** | **Cloudinary** (`cloudinary.com`) | Free tier; already integrated (`USE_CLOUDINARY=True`) |
| **Backend API (`backend/`)** | **Render** Free Web Service | Free tier spins down after 15 min idle (wakes in ~30–50s on request) |
| **Frontend (`frontend/`)** | **Vercel**, **Netlify**, or **Render Static Site** | Always-on, fast global CDN, SPA rewrites included (`vercel.json`, `_redirects`) |
| **Telegram Bot (`telegram_bot/`)** | **Render** Free Web Service (with `PORT` health check) or **Koyeb** Free | `bot.py` automatically serves `GET /health` on `$PORT` so it runs on free web-service tiers |

---

## Step 1: Create Free PostgreSQL (Neon) & Cloudinary

1. **Neon (`neon.tech`)**:
   - Create a free project and copy the **Connection String** (`postgresql://...sslmode=require`).
   - Save this as `DATABASE_URL`.
2. **Cloudinary (`cloudinary.com`)**:
   - Create a free account and copy **Cloud Name**, **API Key**, and **API Secret** from the Dashboard.
   - Product photos uploaded via the Telegram bot or Django Admin will persist safely in Cloudinary instead of ephemeral container disk.

---

## Step 2: Deploy via Render Blueprint (`render.yaml`)

This repo includes [render.yaml](render.yaml) configured for all three Render services (`aastu-thrifts-api`, `aastu-thrifts-bot`, `aastu-thrifts-web`) on the **free** plan.

1. Push your latest code to GitHub (`https://github.com/roba-gm/AASTU-Thrifts.git`).
2. Go to [Render Dashboard](https://dashboard.render.com) → **New +** → **Blueprint** and connect `roba-gm/AASTU-Thrifts`.
3. Fill in the prompted environment variables:

### `aastu-thrifts-api` (Django Backend)
- `DATABASE_URL`: Your Neon PostgreSQL connection string
- `ALLOWED_HOSTS`: `aastu-thrifts-api.onrender.com` (replace with your actual Render backend hostname)
- `SITE_URL`: `https://aastu-thrifts-web.onrender.com` (or your Vercel URL)
- `CORS_ALLOWED_ORIGINS`: `https://aastu-thrifts-web.onrender.com` (comma-separated if you add a custom domain)
- `CSRF_TRUSTED_ORIGINS`: `https://aastu-thrifts-web.onrender.com`
- `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`
- `TELEGRAM_BOT_TOKEN`: From `@BotFather`
- `TELEGRAM_ADMIN_IDS`: Comma-separated Telegram user IDs (e.g., `123456789`)
- `TELEGRAM_BOT_API_SECRET`: Strong random shared secret (must match the bot service)

### `aastu-thrifts-bot` (Telegram Bot)
- `TELEGRAM_BOT_TOKEN`: Same token from `@BotFather`
- `TELEGRAM_ADMIN_IDS`: Same admin IDs
- `DJANGO_API_BASE_URL`: `https://aastu-thrifts-api.onrender.com/api` (your actual backend URL + `/api`)
- `TELEGRAM_BOT_API_SECRET`: Exact same shared secret as the backend

### `aastu-thrifts-web` (Frontend Static Site)
- `VITE_API_BASE_URL`: `https://aastu-thrifts-api.onrender.com/api`
- `VITE_SITE_URL`: `https://aastu-thrifts-web.onrender.com`

---

## Step 3: Seed Initial Data & Create Admin User

Note: Render's free Shell is restricted on some plans, so you can run one-time database setup from your **local PC** pointing `DATABASE_URL` to your Neon DB:

```bash
cd backend
# PowerShell:
$env:DATABASE_URL="postgresql://YOUR_NEON_URL"
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_store
.\.venv\Scripts\python.exe manage.py createsuperuser
```

---

## Alternative: Deploy Frontend on Vercel (Recommended if you want fastest CDN)

1. Import `roba-gm/AASTU-Thrifts` in [Vercel](https://vercel.com).
2. Set **Root Directory** to `frontend`.
3. Add Environment Variables:
   - `VITE_API_BASE_URL` = `https://aastu-thrifts-api.onrender.com/api`
   - `VITE_SITE_URL` = `https://your-project.vercel.app`
4. Deploy (`frontend/vercel.json` handles React Router rewrites automatically).
5. Update `SITE_URL`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS` on Render backend to match your Vercel URL.

---

## Important Free-Tier Caveats

1. **Keeping the Telegram Bot Awake (Free)**:
   - Render Free Web Services sleep after 15 minutes without incoming HTTP requests.
   - Because `telegram_bot/bot.py` uses polling, if it sleeps it won't respond until woken up.
   - Either host the bot on **Koyeb** (free tier) or set up a free **UptimeRobot** (`uptimerobot.com`) / **cron-job.org** HTTP monitor pinging `https://aastu-thrifts-bot.onrender.com/health` every 5–10 minutes (and optionally `https://aastu-thrifts-api.onrender.com/api/health/` so the API stays warm too—note Render allows 750 free instance hours/month per account).
2. **Payment Screenshots (`private_media/`)**:
   - Product photos are stored permanently in Cloudinary (`USE_CLOUDINARY=True`).
   - Customer payment screenshots currently use local filesystem storage (`PRIVATE_MEDIA_ROOT`). On free containers, local disk resets on redeploy/restart. Review payment screenshots promptly in the Telegram bot when notified, or attach persistent disk / object storage later when scaling up.
