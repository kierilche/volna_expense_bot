from app.bot import dp, bot
from app.handlers import router
import asyncio


async def main():
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())