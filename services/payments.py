# services/payments.py
import aiohttp
from decimal import Decimal
from uuid import uuid4
from typing import Dict

from db.payments import PaymentsRepository
from services.botConfig import BotConfig

# === NOWPAYMENTS CONFIG ===
API_URL = "https://api.nowpayments.io/v1"


class PaymentsService:

    @staticmethod
    async def create_crypto_payment(
        *,
        user_id: int,
        bot_id: str,
        crypto: str,
        amount_fiat: Decimal
    ) -> Dict:

        order_id = str(uuid4())
        nowpayments_api_key = BotConfig.nowpayments_api_key()

        headers = {
            "x-api-key": nowpayments_api_key,
            "Content-Type": "application/json"
        }

        payload = {
            "price_amount": str(amount_fiat),
            "price_currency": "pln",
            "pay_currency": crypto.lower(),
            "order_id": order_id,
            "order_description": f"Deposit by user {user_id}",
            "ipn_callback_url": "https://TWOJ-WEBHOOK-URL/webhook"
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{API_URL}/payment",
                json=payload,
                headers=headers,
                timeout=10
            ) as resp:
                response = await resp.json()

        # === SUCCESS ===
        if "order_id" in response:
            pay_amount = Decimal(str(response.get("pay_amount", 0)))

            await PaymentsRepository.create_payment(
                user_id=user_id,
                bot_id=bot_id,
                amount=float(amount_fiat),     # zapisujemy fiat
                crypto_coin=crypto.upper(),
                payment_id=order_id,
                status=response.get("payment_status", "waiting")
            )

            return {
                "payment_id": order_id,
                "address": response["pay_address"],
                "amount_crypto": pay_amount,
                "amount_fiat": amount_fiat,
                "currency": crypto.upper(),
                "status": response.get("payment_status", "waiting")
            }

        # === ERRORS ===
        if response.get("code") == "AMOUNT_MINIMAL_ERROR":
            raise ValueError(response.get("message"))

        raise Exception(f"NOWPayments error: {response}")
