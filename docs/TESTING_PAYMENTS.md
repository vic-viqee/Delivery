# Testing FluxPay payments locally

Use this guide after both repositories are running locally. Delivery owns port
8000 and FluxPay owns port 8001; their Compose stacks are independent.

| Service | Port | Local base URL |
|---|---:|---|
| Delivery frontend | 3000 | `http://localhost:3000` |
| Delivery backend | 8000 | `http://localhost:8000` |
| FluxPay backend | 8001 | `http://localhost:8001` |
| PostgreSQL | 5432 | Delivery |
| MongoDB | 27017 | FluxPay |

Clone the repositories side by side:

```bash
git clone https://github.com/vic-viqee/fluxpay.git
git clone https://github.com/vic-viqee/Delivery.git
```

Create config files in both repositories before starting Docker:

```bash
cp fluxpay/backend/.env.example fluxpay/backend/.env
cp Delivery/backend/.env.example Delivery/backend/.env
cp Delivery/.env.example Delivery/.env.local
```

Then start each stack:

```bash
cd fluxpay && docker compose up -d --build
cd ../Delivery && docker compose up -d --build
```

Check both APIs:

```bash
curl http://localhost:8001/health
curl http://localhost:8000/api/health
```

## 1. Fast checks (no phone, no tunnels)

From each repository's `backend/` directory:

```bash
# FluxPay: raw-byte webhook signing
python -m pytest tests/test_webhook_service.py -q

# Delivery: payment endpoints and signed webhook handling
python -m unittest discover -s tests -q
python init_db.py
python scripts/smoke_payment_webhook.py
```

The smoke script creates a temporary user/order/payment, posts a signed
`payment.success` event through `TestClient`, verifies both status endpoints and
deletes its rows. Expected result ends with `SMOKE OK`.

Build the frontend from the Delivery repository root:

```bash
npm run build
```

## 2. Create a local FluxPay merchant key

Use a real email you control. Signup is form-encoded; login is JSON.

```bash
BASE=http://localhost:8001

curl -s -X POST "$BASE/api/auth/signup" \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'email=you@example.com&password=LocalPass1!&businessName=Local+Test&businessPhoneNumber=254712345678'

TOKEN=$(curl -s -X POST "$BASE/api/auth/login" \
  -H 'Content-Type: application/json' \
  -d '{"email":"you@example.com","password":"LocalPass1!"}' \
  | python3 -c 'import sys,json; print(json.load(sys.stdin)["token"])')

curl -s -X POST "$BASE/api/apikeys/" \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"name":"delivery-local"}'
```

Put the returned key and secret into `Delivery/backend/.env`:

```env
FLUXPAY_API_KEY=fpk_...
FLUXPAY_API_SECRET=...
FLUXPAY_BASE_URL=http://localhost:8001
```

Docker Compose overrides `FLUXPAY_BASE_URL` with
`http://host.docker.internal:8001`, so the backend container can reach the
host. The browser never sees these values.

## 3. Expose both backends

Two tunnels are needed because Daraja calls FluxPay and FluxPay calls Delivery:

```bash
ngrok http 8001   # FLUXPAY_HOST
ngrok http 8000   # DELIVERY_HOST
```

Set the FluxPay callback URL in `fluxpay/backend/.env`:

```env
MPESA_CALLBACK_URL=https://FLUXPAY_HOST/api/mpesa/callback
```

Recreate FluxPay so it reloads the value:

```bash
cd fluxpay
docker compose up -d --force-recreate backend
```

Register Delivery's webhook from `Delivery/backend`:

```bash
python scripts/register_fluxpay_webhook.py \
  --url https://DELIVERY_HOST/api/payments/webhook
```

Copy the printed secret into `Delivery/backend/.env` as
`FLUXPAY_WEBHOOK_SECRET`, then restart Delivery:

```bash
cd ../Delivery
docker compose restart backend
```

Check the webhook with a test ping:

```bash
set -a; . backend/.env; set +a
curl -s -X POST "http://localhost:8001/api/v1/webhooks/WEBHOOK_ID/test" \
  -H "X-API-Key: $FLUXPAY_API_KEY" \
  -H "X-API-Secret: $FLUXPAY_API_SECRET"
```

A healthy receiver returns `{"received":true,"ignored":true}`.

## 4. Full browser flow

1. Open <http://localhost:3000> and register a **customer** account.
2. Add a delivery address with a landmark and nearest stage.
3. Add a product to the cart, open `/checkout`, and edit the phone if needed.
4. Tap **Pay with M-Pesa**. Delivery creates the order immediately, then
   starts the STK push through FluxPay.
5. Approve the prompt. The page polls FluxPay and redirects to the order when
   payment succeeds.

The sandbox test phone is `254708374149`. If no prompt arrives, use the
simulated callback in the next section.

## 5. Simulate Daraja callbacks

Get the checkout request ID:

```bash
cd Delivery
docker compose exec -T postgres psql -U postgres -d delivery \
  -c 'select checkout_request_id, status from payments order by created_at desc limit 1;'
```

Success:

```bash
curl -s -X POST http://localhost:8001/api/mpesa/callback \
  -H 'Content-Type: application/json' \
  -d '{"Body":{"stkCallback":{
    "CheckoutRequestID":"PASTE_ID",
    "ResultCode":0,
    "ResultDesc":"Success",
    "CallbackMetadata":{"Item":[
      {"Name":"MpesaReceiptNumber","Value":"LOCAL-REC-1"},
      {"Name":"Amount","Value":170}
    ]}
  }}}'
```

Failure:

```bash
curl -s -X POST http://localhost:8001/api/mpesa/callback \
  -H 'Content-Type: application/json' \
  -d '{"Body":{"stkCallback":{
    "CheckoutRequestID":"PASTE_ID",
    "ResultCode":1,
    "ResultDesc":"Insufficient balance"
  }}}'
```

FluxPay updates the transaction and sends `payment.success` or
`payment.failed` to the registered Delivery webhook. Check the result:

```bash
docker compose -f Delivery/docker-compose.yml exec -T postgres psql \
  -U postgres -d delivery \
  -c 'select p.status, p.failure_reason, o.payment_status
      from payments p join orders o on o.id = p.order_id
      order by p.created_at desc limit 5;'
```

Successful orders show `SUCCESS` / `success` and the order detail page shows
**Paid**. Failed orders show `FAILED` / `failed` and the failure reason.

## 6. Verify or replay webhook deliveries

Run from `Delivery/` with its `.env` loaded:

```bash
set -a; . backend/.env; set +a

curl -s "http://localhost:8001/api/v1/webhooks/WEBHOOK_ID/deliveries?limit=10" \
  -H "X-API-Key: $FLUXPAY_API_KEY" \
  -H "X-API-Secret: $FLUXPAY_API_SECRET"

curl -s -X POST "http://localhost:8001/api/v1/webhooks/WEBHOOK_ID/replay" \
  -H 'Content-Type: application/json' \
  -H "X-API-Key: $FLUXPAY_API_KEY" \
  -H "X-API-Secret: $FLUXPAY_API_SECRET" \
  -d '{}'
```

Signatures are HMAC-SHA256 over the **exact raw body**. Delivery verifies the
raw bytes before parsing JSON; never re-serialize the payload when checking a
signature.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `401 Invalid webhook signature` | Re-register webhook, copy the new secret, restart Delivery. |
| Webhook delivery has HTTP 404 from ngrok | Tunnel is offline; restart `ngrok http 8000` and re-register. |
| Transaction stays `PENDING` | Check `MPESA_CALLBACK_URL` and restart FluxPay, or inject a callback manually. |
| Payment stays `PENDING` but FluxPay is `FAILED` | Delivery webhook was missed; replay it or poll `/api/payments/gateway-status/<id>`. |
| `Payment gateway is not configured` | Set FluxPay key/secret in `Delivery/backend/.env`. |
| Rider cannot pick up order | Expected until `orders.payment_status = success`. |

Never commit `.env`, `.env.local`, API keys, or webhook secrets.
