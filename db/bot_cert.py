from db.database import Database
from models.bot_cert import BotCert

class BotCertRepository:


    @staticmethod
    async def check_cert(bot_token: str):
        row = await Database.fetchone(
            "SELECT active FROM bots WHERE bot_token =$1",
            bot_token
        )
        return BotCert(bot_cert=row['active']) if row else None
