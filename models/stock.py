from dataclasses import dataclass
from typing import Optional

@dataclass
class ProductStock:
    id: int
    product_id: int
    value: str
    used: bool
    bot_id: str
    user_id: Optional[int] = None
