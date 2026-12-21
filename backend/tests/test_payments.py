"""Tests for the FluxPay-backed payment endpoints (stdlib unittest, no pytest)."""

import hashlib
import hmac
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.security import get_current_user
from app.main import app
from app.models.payment import Payment
from app.models.user import Order


class PaymentFlowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.Session = sessionmaker(bind=self.engine, autocommit=False, autoflush=False)
        self.db = self.Session()

        self.user = SimpleNamespace(id="user-1", phone="254708374149")
        order = Order(
            id="order-1",
            user_id=self.user.id,
            seller_id="seller-1",
            address_id="address-1",
            total=170.0,
            subtotal=120.0,
            delivery_fee=50.0,
            payment_status="pending",
        )
        self.db.add(order)
        self.db.commit()

        settings.FLUXPAY_API_KEY = "fpk_test"
        settings.FLUXPAY_API_SECRET = "secret"
        settings.FLUXPAY_WEBHOOK_SECRET = "webhook-secret"

        def override_db():
            yield self.db

        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[get_current_user] = lambda: self.user
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()
        Base.metadata.drop_all(bind=self.engine)
        self.engine.dispose()

    def _webhook(self, event, data, *, secret=None):
        payload = {"event": event, "timestamp": "2026-12-20T00:00:00+00:00", "data": data}
        raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode()
        signature = hmac.new(
            (secret or settings.FLUXPAY_WEBHOOK_SECRET).encode(), raw, hashlib.sha256
        ).hexdigest()
        return self.client.post(
            "/api/payments/webhook",
            content=raw,
            headers={
                "Content-Type": "application/json",
                "X-Webhook-Signature": signature,
                "X-Webhook-Event": event,
            },
        )

    def test_initiate_stores_payment_and_returns_checkout_id(self):
        fake = AsyncMock(
            return_value={
                "data": {
                    "checkoutRequestId": "ws_CO_123",
                    "status": "PENDING",
                }
            }
        )
        with patch("app.api.endpoints.payments.initiate_payment", fake):
            response = self.client.post(
                "/api/payments/initiate",
                json={"orderId": "order-1", "phoneNumber": "0708374149"},
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["checkoutRequestId"], "ws_CO_123")
        self.assertEqual(data["phoneNumber"], "254708374149")
        self.assertEqual(data["reference"], "DLV-ORD-order-1")

        payment = self.db.query(Payment).filter(Payment.order_id == "order-1").one()
        self.assertEqual(payment.idempotency_key, "DLV-ORD-order-1-1")
        self.assertEqual(payment.amount_kes, 170.0)

    def test_initiate_rejects_invalid_phone(self):
        response = self.client.post(
            "/api/payments/initiate",
            json={"orderId": "order-1", "phoneNumber": "123"},
        )
        self.assertEqual(response.status_code, 400)

    def test_webhook_rejects_bad_signature(self):
        response = self._webhook(
            "payment.success", {"checkoutRequestId": "ws_CO_123"}, secret="wrong"
        )
        self.assertEqual(response.status_code, 401)

    def test_webhook_marks_order_paid_once(self):
        self.db.add(
            Payment(
                id="payment-1",
                order_id="order-1",
                user_id=self.user.id,
                checkout_request_id="ws_CO_123",
                reference="DLV-ORD-order-1",
                idempotency_key="DLV-ORD-order-1-1",
                amount_kes=170.0,
                phone_number="254708374149",
                status="PENDING",
            )
        )
        self.db.commit()

        data = {
            "checkoutRequestId": "ws_CO_123",
            "status": "SUCCESS",
            "amount": 170.0,
            "mpesaReceiptNo": "REC-1",
            "reference": "DLV-ORD-order-1",
        }
        first = self._webhook("payment.success", data)
        second = self._webhook("payment.success", data)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        payment = self.db.query(Payment).filter(Payment.order_id == "order-1").one()
        order = self.db.query(Order).filter(Order.id == "order-1").one()
        self.assertEqual(payment.status, "SUCCESS")
        self.assertEqual(payment.mpesa_receipt_no, "REC-1")
        self.assertEqual(order.payment_status, "success")

    def test_failed_webhook_has_no_reference_but_still_updates_order(self):
        self.db.add(
            Payment(
                id="payment-1",
                order_id="order-1",
                user_id=self.user.id,
                checkout_request_id="ws_CO_456",
                reference="DLV-ORD-order-1",
                idempotency_key="DLV-ORD-order-1-1",
                amount_kes=170.0,
                phone_number="254708374149",
                status="PENDING",
            )
        )
        self.db.commit()

        response = self._webhook(
            "payment.failed",
            {
                "checkoutRequestId": "ws_CO_456",
                "status": "FAILED",
                "failureReason": "Cancelled by customer",
            },
        )

        self.assertEqual(response.status_code, 200)
        payment = self.db.query(Payment).filter(Payment.order_id == "order-1").one()
        order = self.db.query(Order).filter(Order.id == "order-1").one()
        self.assertEqual(payment.status, "FAILED")
        self.assertEqual(payment.failure_reason, "Cancelled by customer")
        self.assertEqual(order.payment_status, "failed")

    def test_gateway_status_poll_reconciles_local_payment(self):
        self.db.add(
            Payment(
                id="payment-1",
                order_id="order-1",
                user_id=self.user.id,
                checkout_request_id="ws_CO_999",
                reference="DLV-ORD-order-1",
                idempotency_key="DLV-ORD-order-1-1",
                amount_kes=170.0,
                phone_number="254708374149",
                status="PENDING",
            )
        )
        self.db.commit()

        fake = AsyncMock(
            return_value={
                "data": {
                    "checkoutRequestId": "ws_CO_999",
                    "status": "SUCCESS",
                    "mpesaReceiptNo": "REC-3",
                }
            }
        )
        with patch("app.api.endpoints.payments.get_gateway_status", fake):
            response = self.client.get("/api/payments/gateway-status/ws_CO_999")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["paymentStatus"], "success")
        payment = self.db.query(Payment).filter(Payment.order_id == "order-1").one()
        self.assertEqual(payment.mpesa_receipt_no, "REC-3")

    def test_status_endpoint_returns_latest_payment(self):
        self.db.add(
            Payment(
                id="payment-1",
                order_id="order-1",
                user_id=self.user.id,
                checkout_request_id="ws_CO_789",
                reference="DLV-ORD-order-1",
                idempotency_key="DLV-ORD-order-1-1",
                amount_kes=170.0,
                phone_number="254708374149",
                status="SUCCESS",
                mpesa_receipt_no="REC-2",
            )
        )
        order = self.db.query(Order).filter(Order.id == "order-1").one()
        order.payment_status = "success"
        self.db.commit()

        response = self.client.get("/api/payments/status?orderId=order-1")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["paymentStatus"], "success")
        self.assertEqual(data["checkoutRequestId"], "ws_CO_789")
        self.assertEqual(data["mpesaReceiptNo"], "REC-2")


if __name__ == "__main__":
    unittest.main()
