from dataclasses import dataclass
from typing import Optional

@dataclass
class Product:
    id: int
    category_id: int
    name: str
    price: float
    description: Optional[str]
    image_id: Optional[str]  # dopasowane do bazy
    bot_id: str
