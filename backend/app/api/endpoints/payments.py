import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fluxpay import FluxPayError, verify_webhook_signature
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.payment import Payment
from app.models.user import Order, User
from app.schemas.schemas import (
    PaymentInitiateRequest,
    PaymentInitiateResponse,
    PaymentStatusResponse,
)
from app.services.payments import (
    get_gateway_status,
    initiate_payment,
    is_configured,
    normalize_phone,
)

logger = logging.getLogger(__name__)
router = APIRouter()


# --- synchronous database helpers (called via run_in_threadpool) ---


def _initiation_context(
    db: Session, order_id: str, user_id: str
) -> tuple[Order | None, Payment | None, int]:
    order = (
        db.query(Order)
        .filter(Order.id == order_id, Order.user_id == user_id)
        .first()
    )
    if not order:
        return None, None, 0

    pending = (
        db.query(Payment)
        .filter(Payment.order_id == order.id, Payment.status == "PENDING")
        .order_by(Payment.created_at.desc())
        .first()
    )
    count = db.query(Payment).filter(Payment.order_id == order.id).count()
    return order, pending, count


def _save_payment(
    db: Session,
    *,
    order_id: str,
    user_id: str,
    checkout_request_id: str,
    reference: str,
    idempotency_key: str,
    amount: float,
    phone_number: str,
    gateway_status: str,
) -> Payment:
    payment = Payment(
        order_id=order_id,
        user_id=user_id,
        checkout_request_id=checkout_request_id,
        reference=reference,
        idempotency_key=idempotency_key,
        amount_kes=amount,
        phone_number=phone_number,
        status=gateway_status,
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return payment


def _find_payment_by_checkout(
    db: Session, checkout_request_id: str, user_id: str | None = None
) -> Payment | None:
    query = db.query(Payment).filter(
        Payment.checkout_request_id == checkout_request_id
    )
    if user_id:
        query = query.filter(Payment.user_id == user_id)
    return query.first()


def _apply_payment_status(
    db: Session, payment: Payment, new_status: str, data: dict[str, Any]
) -> bool:
    if payment.status == new_status:
        return False

    payment.status = new_status
    payment.mpesa_receipt_no = data.get("mpesaReceiptNo")
    payment.failure_reason = data.get("failureReason")

    order = db.query(Order).filter(Order.id == payment.order_id).first()
    if order:
        order.payment_status = "success" if new_status == "SUCCESS" else "failed"
    db.commit()

    logger.info(
        "Order %s payment %s (checkout %s)",
        payment.order_id,
        new_status,
        payment.checkout_request_id,
    )
    return True


def _order_for_payment(db: Session, payment: Payment) -> Order | None:
    return db.query(Order).filter(Order.id == payment.order_id).first()


def _status_response(order: Order, payment: Payment | None) -> PaymentStatusResponse:
    return PaymentStatusResponse(
        orderId=order.id,
        paymentStatus=order.payment_status or "pending",
        checkoutRequestId=payment.checkout_request_id if payment else None,
        amount=payment.amount_kes if payment else None,
        reference=payment.reference if payment else None,
        status=payment.status if payment else None,
        mpesaReceiptNo=payment.mpesa_receipt_no if payment else None,
        failureReason=payment.failure_reason if payment else None,
        updatedAt=payment.updated_at if payment else None,
    )


# --- endpoints ---


async def verify_fluxpay_webhook(request: Request) -> dict:
    """Capture the raw body before JSON parsing, then verify the HMAC signature."""
    raw = await request.body()
    signature = request.headers.get("x-webhook-signature", "")
    if not signature or not verify_webhook_signature(
        raw, signature, settings.FLUXPAY_WEBHOOK_SECRET
    ):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")
    try:
        payload = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid webhook payload") from exc
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Invalid webhook payload")
    return payload


@router.post("/initiate", response_model=PaymentInitiateResponse)
async def initiate_order_payment(
    payload: PaymentInitiateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not is_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Payment gateway is not configured",
        )

    order, pending, count = await run_in_threadpool(
        _initiation_context, db, payload.orderId, current_user.id
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if (order.payment_status or "").lower() == "success":
        raise HTTPException(status_code=400, detail="Order is already paid")

    if pending:
        return PaymentInitiateResponse(
            paymentId=pending.id,
            checkoutRequestId=pending.checkout_request_id,
            amount=pending.amount_kes,
            phoneNumber=pending.phone_number,
            reference=pending.reference,
            status=pending.status,
        )

    try:
        phone_number = normalize_phone(payload.phoneNumber)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    amount = round(float(order.total))
    if amount < 1:
        raise HTTPException(status_code=400, detail="Invalid order amount")

    reference = f"DLV-ORD-{order.id}"
    idempotency_key = f"{reference}-{count + 1}"

    try:
        result = await initiate_payment(
            amount=amount,
            phone_number=phone_number,
            reference=reference,
            description=f"Delivery order {order.id}",
            idempotency_key=idempotency_key,
        )
    except FluxPayError as exc:
        detail = exc.detail or "Payment initiation failed"
        code = 502 if exc.status_code >= 500 else 400
        raise HTTPException(status_code=code, detail=detail) from exc
    except Exception as exc:
        logger.exception("FluxPay initiation failed for order %s", order.id)
        raise HTTPException(status_code=502, detail="Payment initiation failed") from exc

    data = result.get("data") or {}
    checkout_request_id = data.get("checkoutRequestId")
    if not checkout_request_id:
        logger.error("FluxPay initiation returned no checkoutRequestId: %s", result)
        raise HTTPException(status_code=502, detail="Payment gateway returned no request id")

    payment = await run_in_threadpool(
        _save_payment,
        db,
        order_id=order.id,
        user_id=current_user.id,
        checkout_request_id=checkout_request_id,
        reference=reference,
        idempotency_key=idempotency_key,
        amount=float(amount),
        phone_number=phone_number,
        gateway_status=data.get("status") or "PENDING",
    )

    return PaymentInitiateResponse(
        paymentId=payment.id,
        checkoutRequestId=payment.checkout_request_id,
        amount=payment.amount_kes,
        phoneNumber=payment.phone_number,
        reference=payment.reference,
        status=payment.status,
    )


@router.get("/status", response_model=PaymentStatusResponse)
def get_payment_status(
    order_id: str = Query(..., alias="orderId"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = (
        db.query(Order)
        .filter(Order.id == order_id, Order.user_id == current_user.id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    payment = (
        db.query(Payment)
        .filter(Payment.order_id == order.id)
        .order_by(Payment.created_at.desc())
        .first()
    )
    return _status_response(order, payment)


@router.get("/gateway-status/{checkout_request_id}", response_model=PaymentStatusResponse)
async def sync_gateway_payment_status(
    checkout_request_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Poll FluxPay directly and reconcile locally (fallback for missed webhooks)."""
    payment = await run_in_threadpool(
        _find_payment_by_checkout, db, checkout_request_id, current_user.id
    )
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")

    try:
        result = await get_gateway_status(checkout_request_id)
    except FluxPayError as exc:
        raise HTTPException(status_code=502, detail=exc.detail or "Gateway error") from exc
    except Exception as exc:
        logger.exception("FluxPay status check failed for %s", checkout_request_id)
        raise HTTPException(status_code=502, detail="Payment gateway error") from exc

    data = result.get("data") or {}
    new_status = str(data.get("status") or "").upper()
    updated = False
    if new_status in ("SUCCESS", "FAILED"):
        updated = await run_in_threadpool(
            _apply_payment_status, db, payment, new_status, data
        )
    if not updated:
        await run_in_threadpool(db.refresh, payment)

    order = await run_in_threadpool(_order_for_payment, db, payment)
    return _status_response(order, payment)


@router.post("/webhook")
async def fluxpay_webhook(
    payload: dict = Depends(verify_fluxpay_webhook),
    db: Session = Depends(get_db),
):
    """Receive signed FluxPay events and mark the matching order as paid/failed."""
    event = payload.get("event")
    if event not in ("payment.success", "payment.failed"):
        return {"received": True, "ignored": True}

    data = payload.get("data") or {}
    checkout_request_id = data.get("checkoutRequestId")
    if not checkout_request_id:
        return {"received": True, "ignored": True}

    payment = await run_in_threadpool(_find_payment_by_checkout, db, checkout_request_id)
    if not payment:
        logger.warning("Unknown FluxPay checkoutRequestId: %s", checkout_request_id)
        return {"received": True, "ignored": True}

    new_status = "SUCCESS" if event == "payment.success" else "FAILED"
    await run_in_threadpool(_apply_payment_status, db, payment, new_status, data)
    return {"received": True}
