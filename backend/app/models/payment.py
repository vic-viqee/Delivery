import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, String, Text

from app.core.database import Base


class Payment(Base):
    """A single M-Pesa STK initiation handled by FluxPay for a Delivery order."""

    __tablename__ = "payments"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    order_id = Column(String(36), ForeignKey("orders.id"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    checkout_request_id = Column(
        String(255), nullable=False, unique=True, index=True
    )
    reference = Column(String(255), nullable=False)
    idempotency_key = Column(String(255), nullable=False)
    amount_kes = Column(Float, nullable=False)
    phone_number = Column(String(15), nullable=False)
    status = Column(String(20), nullable=False, default="PENDING")
    mpesa_receipt_no = Column(String(50))
    failure_reason = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
