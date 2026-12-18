# Delivery — Grocery Delivery Platform for Embu

> Fast, reliable grocery delivery for Embu, Kenya. Built around a hyper-local addressing system (landmarks, matatu/boda stages, Plus Codes and voice notes) so riders can find customers even where street addresses don't exist.

![Next.js 16](https://img.shields.io/badge/Next.js-16-black?style=flat-square&logo=next.js)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104-green?style=flat-square&logo=fastapi)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-14%2B-blue?style=flat-square&logo=postgresql)
![PWA manifest](https://img.shields.io/badge/PWA-manifest-purple?style=flat-square)

## What's here

This repository is the whole app. The repository root **is** the Next.js frontend; the FastAPI backend lives in `backend/`. There is no `web/` subfolder inside the clone.

| Layer | Technology |
|-------|------------|
| Frontend | Next.js 16 (App Router), React 19, TypeScript |
| UI | shadcn/ui, Tailwind CSS v4, next-themes |
| State | Zustand (persistent cart and auth state) |
| Backend | FastAPI, SQLAlchemy, Pydantic |
| Database | PostgreSQL |
| Auth | JWT (phone + password) |
| Hosting | Vercel (frontend) + any Python host (backend) |

### Feature status (quick version)

- **Working:** phone login/registration, product browsing and search, cart, addresses (with Embu-specific fields), checkout/order placement, order history, rider/seller/admin dashboards, API health check.
- **Not wired up yet:** live M-Pesa STK push, Mapbox maps, push notifications, service worker / offline browsing, product ratings. Product images come from Unsplash/Cloudinary URLs; the PWA manifest exists, but the referenced icon PNGs and service worker are not included yet.

See `FEATURES.md` for the full checklist.

## Prerequisites

- **Node.js 20.9 or newer** (Next.js 16 dropped Node 18) and npm
- **Python 3.11** (pinned in `backend/runtime.txt`; the pinned dependencies do not build on newer versions such as 3.14)
- **PostgreSQL 14+**, running locally or reachable by connection string

## Getting started

### 1. Clone and create the database

```bash
git clone https://github.com/vic-viqee/Delivery.git
cd Delivery

# Ubuntu/Debian example
sudo apt update && sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql          # required on WSL / if the service isn't running yet
# Alternative on systems without systemd: sudo service postgresql start
sudo -u postgres createdb delivery
sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'postgres';"
```

The default connection string is `postgresql://postgres:postgres@localhost:5432/delivery`. If you use a different user, password or database name, change `DATABASE_URL` in `backend/.env`.

### 2. Backend (terminal 1)

```bash
cd backend
python3.11 -m venv venv          # use Python 3.11
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Optional: edit .env if your database credentials differ

# Create tables and insert a small demo catalogue
python init_db.py

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API is now at <http://localhost:8000>, with interactive docs at <http://localhost:8000/docs>.

> `init_db.py` is safe to re-run. It only creates missing tables and inserts the demo seller, categories and products once. Without it, the home page will be empty because the frontend reads products from the API.

### 3. Frontend (terminal 2, from the repository root)

```bash
npm install
cp .env.example .env.local   # optional: API URL defaults to http://localhost:8000
npm run dev
```

Open <http://localhost:3000>.

## Testing (manual smoke checks)

There is no automated test suite shipped in this repository. Use these checks after starting both servers.

### API

```bash
curl http://localhost:8000/api/health
# {"status":"healthy","service":"Delivery API"}

curl "http://localhost:8000/api/products?limit=8"
# A JSON array containing the demo products from init_db.py
```

You can also try the endpoints interactively at <http://localhost:8000/docs>.

### Frontend

1. <http://localhost:3000> — home page shows categories and the demo products (loading skeletons appear briefly while the API responds).
2. Try search and category browsing.
3. Add a product to the cart and open the cart sheet.
4. Register/login with a phone number and password.
5. Visit `/addresses` and add an address with a landmark, nearest stage and Plus Code.
6. Check that `/rider`, `/seller` and `/admin` routes render their dashboards.

### Build checks

```bash
npm run lint
npm run build
```

Both must pass before submitting changes.

## Environment variables

### Backend — `backend/.env`

| Variable | Description | Required |
|----------|-------------|----------|
| `DATABASE_URL` | PostgreSQL connection string | Yes |
| `SECRET_KEY` | JWT signing key (use a long random value) | Yes |
| `M_PESA_CONSUMER_KEY`, `M_PESA_CONSUMER_SECRET`, `M_PESA_SHORTCODE`, `M_PESA_PASSKEY` | Safaricom API credentials | No |
| `MAPBOX_ACCESS_TOKEN`, `OPENCAGE_API_KEY` | Maps/geocoding | No |
| `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | Image uploads | No |

### Frontend — `.env.local`

| Variable | Description | Required |
|----------|-------------|----------|
| `NEXT_PUBLIC_API_URL` | Backend base URL, no trailing slash. Defaults to `http://localhost:8000` | No |

The frontend code currently reads only `NEXT_PUBLIC_API_URL`. Older docs mentioned a `NEXT_PUBLIC_MAPBOX_TOKEN`, but no frontend code uses it.

## Project structure

```
Delivery/                      # repository root = Next.js app
├── src/
│   ├── app/
│   │   ├── (main)/            # Home, products, cart, checkout, orders, addresses, account
│   │   ├── (auth)/            # Login and registration
│   │   ├── rider/             # Rider dashboard, orders, earnings, apply
│   │   ├── seller/            # Seller dashboard, products, orders, earnings, apply
│   │   ├── admin/             # Admin login, users, orders
│   │   └── layout.tsx         # Root layout
│   ├── components/            # ui/ (shadcn), layout/, address/, cart/, auth/, rider/, seller/, admin/, theme/
│   ├── stores/                # Zustand stores (cart, auth)
│   ├── lib/                   # API client and utilities
│   └── types/                 # Shared TypeScript types
├── public/                    # manifest.json and starter SVGs
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI entry point and routes
│   │   ├── api/endpoints/     # auth, products, orders, addresses, riders
│   │   ├── core/              # config, database, security
│   │   ├── models/            # SQLAlchemy models
│   │   └── schemas/           # Pydantic schemas
│   ├── init_db.py             # Create tables + demo seed data
│   ├── requirements.txt
│   ├── runtime.txt
│   └── .env.example
├── .env.example               # Frontend env template
├── AGENTS.md                  # Guidance for AI assistants
├── FEATURES.md                # Feature checklist
└── README.md
```

## Deployment

- **Frontend:** deploy the repository root to Vercel (`vercel`); set `NEXT_PUBLIC_API_URL` to the public backend URL.
- **Backend:** deploy `backend/` to any Python host (Railway, Render, Fly, etc.). Install `requirements.txt`, set the environment variables above, run `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, and run `python init_db.py` once against the production database.
- **Database:** any managed PostgreSQL instance; set `DATABASE_URL` on the backend.

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `npm run dev` fails with a Node version error | Use Node 20.9+ (`node -v`). |
| `pip install` fails to build `pydantic-core` or `psycopg2-binary` | Use Python 3.11 (`python3.11 -m venv venv`); the pinned versions have no wheels for Python 3.14. |
| Backend fails to import `pydantic_settings` | Reinstall with `pip install -r requirements.txt`. |
| `relation "products" does not exist` | Run `cd backend && python init_db.py`. |
| Home page is empty | The API has no products; run `python init_db.py` or add products via a seller account. |
| `could not connect to server` from the backend | Check PostgreSQL is running (`sudo systemctl status postgresql`) and start it with `sudo systemctl start postgresql` or `sudo service postgresql start`; also verify `DATABASE_URL`. |
| Frontend shows network errors | Ensure the backend is running and `NEXT_PUBLIC_API_URL` points to it. |
| Port already in use | Stop the other process or pass `--port 8001` to uvicorn / `-p 3001` to `next dev` and update the env var. |

## Contributing

1. Fork the repository and create a feature branch.
2. Make your change, then run `npm run lint` and `npm run build` (and start the backend to confirm it boots).
3. Update `FEATURES.md` / `AGENTS.md` when behaviour or guidance changes.
4. Open a pull request.

## License

Proprietary; for demonstration purposes.
