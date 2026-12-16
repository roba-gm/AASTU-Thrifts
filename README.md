# AASTU Thrifts

**More Style, Less Spending.**

Full-stack e-commerce platform for **AASTU Thrifts**, a campus-based vintage and thrift clothing store serving students at Addis Ababa Science and Technology University (AASTU), Ethiopia.

## Architecture

- `backend/` — Django 5.1 + Django REST Framework + Simple JWT + PostgreSQL (with `DB_ENGINE=sqlite` option for local dev/testing)
- `frontend/` — React + Vite + Tailwind CSS + React Router + Axios
- `telegram_bot/` — Private administration bot (`python-telegram-bot`) communicating with Django via authenticated API headers (`X-Telegram-Bot-Secret` and `X-Telegram-Admin-Id`)

## Key Features

- **Customer Storefront**: Editorial vintage design in Deep Navy (`#142638`) and Terracotta (`#CC5933`), responsive mobile-first layout, `"Free delivery in AASTU campus"` announcement bar on every page, search/filtering/sorting, product detail galleries, cart, and campus checkout.
- **Free Campus Delivery**: Delivery within AASTU campus is always free (`total_amount = subtotal`). No delivery fees are calculated or charged.
- **Manual Payment Verification**: Telebirr and Bank Transfer instructions configured via `StoreSettings`. Customers upload payment screenshots stored in `private_media/` (never publicly served via `/media/`), and admins verify transactions manually via Telegram or Django Admin.
- **Concurrency & Inventory Safety**: Atomic order creation with `select_for_update()` row locking prevents double-purchasing unique vintage items, with automatic release of expired unpaid reservations.
- **Telegram Administration**: `/start`, `/orders`, `/pending`, `/payments`, `/products`, `/addproduct`, `/sales`, `/help`, plus inline receipt viewing, payment approval/rejection, and order status updates.

## Setup Instructions

### 1. Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env (set DB_ENGINE=sqlite for quick local dev, or configure PostgreSQL)
python manage.py makemigrations
python manage.py migrate
python manage.py seed_store
python manage.py createsuperuser
python manage.py runserver
```

Run backend tests:

```bash
python manage.py test tests
```

### 2. Telegram Bot

```bash
cd telegram_bot
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set TELEGRAM_BOT_TOKEN, TELEGRAM_ADMIN_IDS, and matching TELEGRAM_BOT_API_SECRET
python bot.py
```

### 3. Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Build for production:

```bash
npm run build
```

## Production Deployment

- **Backend**: Serve with `gunicorn config.wsgi:application` behind HTTPS, set `DEBUG=False`, configure PostgreSQL via `DATABASE_URL`, and enable `USE_CLOUDINARY=True` for persistent product media.
- **Frontend**: Deploy the `frontend/dist` build to Vercel, Netlify, or Cloudflare Pages with `VITE_API_BASE_URL` pointing to your HTTPS backend API.
- **Telegram Bot**: Run `python bot.py` as a persistent background worker/service (e.g., systemd, Railway, or Render worker).
