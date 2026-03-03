class Payment:
    def __init__(self, user_id: int, bot_id: str, amount: float, crypto_coin: str, payment_id: str, status: str):
        self.user_id = user_id
        self.bot_id = bot_id
        self.amount = amount
        self.crypto_coin = crypto_coin
        self.payment_id = payment_id
        self.status = status
