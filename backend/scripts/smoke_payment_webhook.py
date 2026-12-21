"""End-to-end webhook smoke test against Delivery's real local database.

Creates a temporary user/order/payment, sends a correctly signed FluxPay
webhook through TestClient, checks the status endpoints, then removes the rows.

Run from the backend directory:

    python scripts/smoke_payment_webhook.py
"""

import hashlib
import hmac
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.database import SessionLocal  # noqa: E402
from app.core.security import create_access_token  # noqa: E402
from app.main import app  # noqa: E402
from app.models.payment import Payment  # noqa: E402
from app.models.user import Address, Order, User  # noqa: E402

SECRET = "local-smoke-secret"
USER_ID = "smoke-user-local"
ORDER_ID = "smoke-order-local"
ADDRESS_ID = "smoke-address-local"
PAYMENT_ID = "smoke-payment-local"
CHECKOUT_ID = "ws_CO_smoke_local"


def cleanup(db) -> None:
    db.query(Payment).filter(Payment.order_id == ORDER_ID).delete()
    db.query(Order).filter(Order.id == ORDER_ID).delete()
    db.query(Address).filter(Address.user_id == USER_ID).delete()
    db.query(User).filter(User.id == USER_ID).delete()
    db.commit()


def main() -> int:
    settings.FLUXPAY_WEBHOOK_SECRET = SECRET

    db = SessionLocal()
    try:
        cleanup(db)
        db.add(
            User(
                id=USER_ID,
                phone="254708374149",
                name="Smoke Tester",
                password_hash="not-used",
                role="CUSTOMER",
            )
        )
        db.flush()
        db.add(
            Address(
                id=ADDRESS_ID,
                user_id=USER_ID,
                name="Smoke Home",
                latitude=0.0,
                longitude=0.0,
                landmark="Test stage",
            )
        )
        db.flush()
        db.add(
            Order(
                id=ORDER_ID,
                user_id=USER_ID,
                seller_id="demo-seller",
                address_id=ADDRESS_ID,
                total=170.0,
                subtotal=120.0,
                delivery_fee=50.0,
                payment_status="pending",
            )
        )
        db.flush()
        db.add(
            Payment(
                id=PAYMENT_ID,
                order_id=ORDER_ID,
                user_id=USER_ID,
                checkout_request_id=CHECKOUT_ID,
                reference=f"DLV-ORD-{ORDER_ID}",
                idempotency_key=f"DLV-ORD-{ORDER_ID}-1",
                amount_kes=170.0,
                phone_number="254708374149",
                status="PENDING",
            )
        )
        db.commit()
    finally:
        db.close()

    payload = {
        "event": "payment.success",
        "timestamp": "2026-12-20T00:00:00+00:00",
        "data": {
            "checkoutRequestId": CHECKOUT_ID,
            "status": "SUCCESS",
            "amount": 170.0,
            "mpesaReceiptNo": "SMOKE-REC",
            "reference": f"DLV-ORD-{ORDER_ID}",
        },
    }
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode()
    signature = hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest()
    token = create_access_token({"sub": USER_ID})
    headers = {"Authorization": f"Bearer {token}"}

    try:
        with TestClient(app) as client:
            good = client.post(
                "/api/payments/webhook",
                content=raw,
                headers={
                    "Content-Type": "application/json",
                    "X-Webhook-Signature": signature,
                },
            )
            bad = client.post(
                "/api/payments/webhook",
                content=raw,
                headers={"Content-Type": "application/json", "X-Webhook-Signature": "bad"},
            )
            status = client.get(f"/api/payments/status?orderId={ORDER_ID}", headers=headers)
            order = client.get(f"/api/orders/{ORDER_ID}", headers=headers)

        print("valid webhook:   ", good.status_code, good.json())
        print("bad signature:   ", bad.status_code, bad.json())
        print("payment status:  ", status.json())
        print("order payment:   ", order.json()["payment_status"])

        assert good.status_code == 200
        assert bad.status_code == 401
        assert status.json()["paymentStatus"] == "success"
        assert status.json()["mpesaReceiptNo"] == "SMOKE-REC"
        assert order.json()["payment_status"] == "success"
        print("SMOKE OK")
        return 0
    finally:
        cleanup_db = SessionLocal()
        try:
            cleanup(cleanup_db)
        finally:
            cleanup_db.close()


if __name__ == "__main__":
    sys.exit(main())
