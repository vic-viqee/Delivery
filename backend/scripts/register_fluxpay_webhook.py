"""Register (or re-register) Delivery's FluxPay webhook.

Run from the backend directory:

    python scripts/register_fluxpay_webhook.py --url https://<ngrok-host>/api/payments/webhook

Useful for local development, where the public ngrok URL changes between runs.
FluxPay has no update endpoint, so an existing webhook with the same name is
deleted before the new one is registered.
"""

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fluxpay import FluxClient, FluxConfig  # noqa: E402

from app.core.config import settings  # noqa: E402

WEBHOOK_NAME = "Delivery"
EVENTS = ["payment.success", "payment.failed"]


async def register(url: str) -> None:
    config = FluxConfig(
        api_key=settings.FLUXPAY_API_KEY,
        api_secret=settings.FLUXPAY_API_SECRET,
        base_url=settings.FLUXPAY_BASE_URL,
    )

    async with FluxClient(config) as client:
        existing = (await client.list_webhooks()).get("data") or []
        for webhook in existing:
            if webhook.get("name") == WEBHOOK_NAME:
                await client.delete_webhook(webhook["id"])
                print(f"Removed old webhook {webhook['id']}")

        result = await client.register_webhook(
            url, name=WEBHOOK_NAME, events=EVENTS
        )

    data = result.get("data") or {}
    print(f"Registered webhook {data.get('id')} -> {url}")
    print("Set FLUXPAY_WEBHOOK_SECRET in backend/.env to:")
    print(data.get("secret"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True, help="Public webhook URL")
    args = parser.parse_args()
    asyncio.run(register(args.url))
