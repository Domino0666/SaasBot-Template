from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class User:
    tg_id: int
    bot_id: str
    balance: float = 0.0
    created_at: Optional[datetime] = None
