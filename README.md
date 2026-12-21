# Delivery — Grocery Delivery Platform for Embu

Fast, reliable grocery delivery for Embu, Kenya. The app uses a hyper-local
address system (landmarks, matatu/boda stages, Plus Codes and voice notes) so
riders can find customers even where street addresses don't exist.

## Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 16 (App Router), React 19, TypeScript |
| UI | shadcn/ui, Tailwind CSS v4, next-themes |
| State | Zustand (persistent cart and auth state) |
| Backend | FastAPI, SQLAlchemy, Pydantic |
| Database | PostgreSQL 16 |
| Auth | JWT (phone + password) |
| Payments | M-Pesa STK Push through [FluxPay](https://github.com/vic-viqee/fluxpay) |

Customer, seller, rider and admin flows are included. Card payments, Mapbox
maps, push notifications and offline browsing are not implemented yet.

## 1. Clone and configure

```bash
git clone https://github.com/vic-viqee/Delivery.git
cd Delivery

cp backend/.env.example backend/.env
cp .env.example .env.local
```

Edit `backend/.env`. For local development the defaults are usually fine, but
set `SECRET_KEY` to a long random value. Payments need these values from your
FluxPay merchant dashboard:

```env
FLUXPAY_API_KEY=fpk_...
FLUXPAY_API_SECRET=...
FLUXPAY_BASE_URL=http://localhost:8001
FLUXPAY_WEBHOOK_SECRET=...
```

Leave `FLUXPAY_WEBHOOK_SECRET` blank until you register the webhook in step 4.
Never commit `.env`, `.env.local`, API keys, or webhook secrets.

## 2. Run locally with Docker (recommended)

The Compose stack starts PostgreSQL, the FastAPI backend (port 8000) and the
frontend (port 3000). The backend runs `init_db.py` automatically, creating
tables and a small demo catalogue.

```bash
docker compose up -d --build
curl http://localhost:8000/api/health
# {"status":"healthy","service":"Delivery API"}
```

Open <http://localhost:3000>. Register a customer account, add an address, add
products to the cart, then open `/checkout`.

Useful commands:

```bash
docker compose logs -f backend
docker compose restart backend
docker compose down          # stop, keep database data
docker compose down -v       # stop and erase local data
```

The backend container reaches a locally running FluxPay backend through
`host.docker.internal:8001`. The browser always talks to Delivery at
`http://localhost:8000`; FluxPay credentials stay server-side.

### Manual run instead of Docker

Requirements: Node.js 20.9+, Python 3.11, PostgreSQL 14+.

```bash
# terminal 1
cd backend
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python init_db.py
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# terminal 2
npm install
npm run dev
```

`.env.local` defaults `NEXT_PUBLIC_API_URL` to `http://localhost:8000`.

## 3. Run FluxPay locally

Clone FluxPay next to this repository and start its own Compose stack:

```bash
cd ../fluxpay
cp backend/.env.example backend/.env
docker compose up -d --build
curl http://localhost:8001/health
```

See the [FluxPay README](../fluxpay/README.md) for Daraja credentials and API
key setup. The two stacks are independent; tunnels stay manual.

## 4. Configure FluxPay webhooks

Daraja and FluxPay need public HTTPS URLs. Start two tunnels in separate
terminals:

```bash
ngrok http 8001   # FluxPay M-Pesa callback
ngrok http 8000   # Delivery payment webhook
```

Set the FluxPay tunnel URL in `fluxpay/backend/.env`:

```env
MPESA_CALLBACK_URL=https://YOUR_FLUXPAY_HOST/api/mpesa/callback
```

Recreate the FluxPay backend so it reloads the value:

```bash
docker compose -f ../fluxpay/docker-compose.yml up -d --force-recreate backend
```

Register Delivery's webhook from this repository:

```bash
cd backend
pip install -r requirements.txt  # if not already installed
python scripts/register_fluxpay_webhook.py \
  --url https://YOUR_DELIVERY_HOST/api/payments/webhook
```

Copy the printed secret into `backend/.env` as `FLUXPAY_WEBHOOK_SECRET`, then
restart Delivery:

```bash
docker compose restart backend
```

The script replaces the previous webhook named `Delivery`, which is useful
because ngrok URLs change between runs.

## 5. Test a payment

1. Register/log in as a customer in the browser.
2. Add an address with a landmark and nearest stage.
3. Add a product to the cart and open `/checkout`.
4. Edit the M-Pesa phone number if needed, then tap **Pay with M-Pesa**.
5. Approve the STK prompt. The page polls FluxPay and redirects to the order
   when payment succeeds.

The sandbox test phone is `254708374149`. A buyer account is required; seller
and rider accounts cannot check out. Riders only see paid orders as available.

If no STK prompt arrives, post a simulated callback to **FluxPay**. Get the
`checkoutRequestId` from the waiting page or from Delivery's database:

```bash
docker compose exec -T postgres psql -U postgres -d delivery \
  -c 'select checkout_request_id from payments order by created_at desc limit 1;'
```

```bash
curl -s -X POST http://localhost:8001/api/mpesa/callback \
  -H 'Content-Type: application/json' \
  -d '{"Body":{"stkCallback":{
    "CheckoutRequestID":"PASTE_CHECKOUT_REQUEST_ID",
    "ResultCode":0,
    "ResultDesc":"Success",
    "CallbackMetadata":{"Item":[
      {"Name":"MpesaReceiptNumber","Value":"LOCAL-REC-1"},
      {"Name":"Amount","Value":170}
    ]}
  }}}'
```

For a failure, use `ResultCode: 1` and a `ResultDesc` such as `Insufficient
balance`; no `CallbackMetadata` is needed. Signed webhook details and a longer
walkthrough are in [docs/TESTING_PAYMENTS.md](docs/TESTING_PAYMENTS.md).

## 6. Automated checks

```bash
# Delivery payment/webhook tests
cd backend
python -m unittest discover -s tests -q
python scripts/smoke_payment_webhook.py   # needs running API + database

# Frontend build
cd ..
npm run lint
npm run build
```

## Environment variables

### Backend — `backend/.env`

| Variable | Description | Required |
|---|---|---|
| `DATABASE_URL` | PostgreSQL connection string | Yes |
| `SECRET_KEY` | JWT signing key | Yes |
| `FLUXPAY_API_KEY`, `FLUXPAY_API_SECRET` | FluxPay credentials; server-side only | For payments |
| `FLUXPAY_BASE_URL` | FluxPay root URL; SDK appends `/api/v1` | No |
| `FLUXPAY_WEBHOOK_SECRET` | Secret returned when registering webhook | For webhooks |
| `MAPBOX_ACCESS_TOKEN`, `OPENCAGE_API_KEY` | Maps/geocoding | No |
| `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | Image uploads | No |

### Frontend — `.env.local`

| Variable | Description | Required |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | Backend base URL, no trailing slash. Defaults to `http://localhost:8000` | No |

## Project structure

```text
Delivery/
├── src/
│   ├── app/                 # home, auth, checkout, orders, rider/seller/admin
│   ├── components/          # UI, address, cart and dashboard components
│   ├── stores/              # Zustand cart/auth/location stores
│   ├── lib/                 # API client and snake_case mappers
│   └── types/               # shared TypeScript types
├── backend/
│   ├── app/api/endpoints/   # auth, products, orders, addresses, payments, riders
│   ├── app/models/          # SQLAlchemy models
│   ├── app/services/        # FluxPay wrapper
│   ├── scripts/             # webhook registration and smoke test
│   ├── tests/               # unittest payment flow tests
│   ├── init_db.py
│   └── .env.example
├── docs/TESTING_PAYMENTS.md
├── docker-compose.yml
└── README.md
```

## Deployment

- Frontend: deploy the repository root to Vercel and set `NEXT_PUBLIC_API_URL`.
- Backend: deploy `backend/` to any Python host. Install `requirements.txt`, set
  the environment variables above, run `python init_db.py` once, then start
  `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- Database: any managed PostgreSQL instance; set `DATABASE_URL`.
- Webhooks: after deployment, re-register the webhook with the public backend
  URL and update `FLUXPAY_WEBHOOK_SECRET`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Home page is empty | Run `python init_db.py` (Docker does this automatically). |
| `Payment gateway is not configured` | Set `FLUXPAY_API_KEY` and `FLUXPAY_API_SECRET`. |
| `401 Invalid webhook signature` | Update `FLUXPAY_WEBHOOK_SECRET` and restart Delivery. |
| Payment stays `PENDING` | Check the ngrok tunnel, `MPESA_CALLBACK_URL`, and FluxPay webhook deliveries. |
| Webhook 404 from ngrok | The Delivery tunnel expired; restart `ngrok http 8000` and re-register. |
| Rider says "Order is not paid yet" | Expected until payment succeeds; riders are gated on paid orders. |
| `pip install` fails on Python 3.14 | Use Python 3.11, as pinned in `backend/runtime.txt`. |
| Frontend shows network errors | Ensure the backend is running and `NEXT_PUBLIC_API_URL` points to it. |

## License

Proprietary; for demonstration purposes.
