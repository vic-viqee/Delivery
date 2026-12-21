"""Thin wrapper around the FluxPay Python SDK.

FluxPay credentials never leave the backend. A generous HTTP timeout is used
because the hosted gateway runs on a free tier that can cold-start.
"""

import re
from typing import Any

import httpx
from fluxpay import FluxClient, FluxConfig, FluxPayError

from app.core.config import settings

PHONE_RE = re.compile(r"^(?:254|\+254|0)([17]\d{8})$")


def normalize_phone(phone_number: str) -> str:
    """Return a Daraja-compatible 2547.../2541... number, or raise ValueError."""
    match = PHONE_RE.match((phone_number or "").strip())
    if not match:
        raise ValueError("Enter a valid Kenyan M-Pesa phone number")
    return f"254{match.group(1)}"


def flux_config() -> FluxConfig:
    return FluxConfig(
        api_key=settings.FLUXPAY_API_KEY,
        api_secret=settings.FLUXPAY_API_SECRET,
        base_url=settings.FLUXPAY_BASE_URL,
    )


def is_configured() -> bool:
    return bool(settings.FLUXPAY_API_KEY and settings.FLUXPAY_API_SECRET)


async def initiate_payment(
    *,
    amount: float,
    phone_number: str,
    reference: str,
    description: str,
    idempotency_key: str,
) -> dict[str, Any]:
    """Start an STK push and return FluxPay's response envelope."""
    async with httpx.AsyncClient(timeout=90) as http:
        async with FluxClient(flux_config(), client=http) as client:
            return await client.initiate_payment(
                amount=amount,
                phone_number=phone_number,
                reference=reference,
                description=description,
                idempotency_key=idempotency_key,
            )


async def get_gateway_status(checkout_request_id: str) -> dict[str, Any]:
    """Query FluxPay directly (used as a polling fallback when a webhook is missed)."""
    async with httpx.AsyncClient(timeout=90) as http:
        async with FluxClient(flux_config(), client=http) as client:
            return await client.get_payment_status(checkout_request_id)


__all__ = [
    "FluxPayError",
    "get_gateway_status",
    "initiate_payment",
    "is_configured",
    "normalize_phone",
]
