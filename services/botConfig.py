from typing import Optional, List
from db.bot import BotRepository


class BotConfig:
    _menu_image_id: Optional[str] = None
    _admin_ids: Optional[List[int]] = []
    _nowpayments_api_key: Optional[str] = None
    _bot_name: Optional[str] = None
    _first_start: Optional[bool] = None

    @classmethod
    async def load(cls, bot_id: str):
        """
        Ładuje konfigurację bota z bazy ( /reload aby ponowic )
        """
        cls._menu_image_id = await BotRepository.get_image_id(bot_id)
        cls._admin_ids = await BotRepository.get_admin_ids(bot_id)
        cls._nowpayments_api_key = await BotRepository.get_nowpayments_api_key(bot_id)
        cls._bot_name = await BotRepository.get_bot_name(bot_id)
        cls._first_start = await BotRepository.is_first_start(bot_id)

    # === GETTERY (SYNC!) ===

    @classmethod
    def menu_image_id(cls) -> Optional[str]:
        return cls._menu_image_id

    @classmethod
    def admin_ids(cls) -> Optional[List[int]]:
        print(cls._admin_ids, flush=True)
        return cls._admin_ids

    @classmethod
    def nowpayments_api_key(cls) -> Optional[str]:
        return cls._nowpayments_api_key

    @classmethod
    def bot_name(cls) -> Optional[str]:
        return cls._bot_name

    @classmethod
    def check_is_first_start(cls) -> Optional[str]:
        return cls._first_start

