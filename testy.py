# webhook = \
#     {
#       "actually_paid": 0.01915828,
#       "actually_paid_at_fiat": 5,
#       "fee": {
#         "currency": "ltc",
#         "depositFee": "0.0001",
#         "serviceFee": "0.0002",
#         "withdrawalFee": "0"
#       },
#       "invoice_id": None,
#       "order_description": "Deposit by user 1234567890",
#       "order_id": "9b5bd6d6a6414e8696017d21599a9419",
#       "outcome_amount": 0.002295,
#       "outcome_currency": "ltc",
#       "parent_payment_id": None,
#       "pay_address": "LcT1AbCDefGhijKLMnopQrsTUVwXyz1234",
#       "pay_amount": 0.0023,
#       "pay_currency": "ltc",
#       "payin_extra_id": "null",
#       "payment_extra_ids": None,
#       "payment_id": 1234567890,
#       "payment_status": "confirmed",
#       "price_amount": 5,
#       "price_currency": "usd",
#       "purchase_id": "9876543210"
#     }
#
#
# import requests
#
# WEBHOOK_URL = "http://127.0.0.1:3000/webhook/"
#
# def send_webhook():
#     response = requests.post(WEBHOOK_URL, json=webhook)
#     print(f"Status code: {response.status_code}")
#     print(f"Response: {response.text}")
#
# send_webhook()
#
#
# import db.payments as payments
# import db.database
#
#

# from uuid import uuid4
#
# print(uuid4())

