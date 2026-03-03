from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class PurchaseHistory:
    id: int
    user_id: int
    product_id: int
    product_name: str
    price: float
    stock_value: Optional[float]
    created_at: datetime
    bot_id: str
