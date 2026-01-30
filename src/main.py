import asyncio
import os
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from dotenv import load_dotenv
from src.database import init_db
from src.scraper import start_scraping
from src.backup import create_dump

load_dotenv()

async def main_test():
    print("ТЕСТ: Ініціалізація бази...")
    await init_db()

    print("ТЕСТ: Запуск скрапера...")
    await start_scraping()

    print("ТЕСТ: Створення дампу...")
    await asyncio.to_thread(create_dump)

    print("ТЕСТ ЗАВЕРШЕНО.")



async def main():
    print("Запуск застосунку...")

    try:
        await init_db()
        print("База даних готова.")
    except Exception as e:
        print(f"Помилка ініціалізації БД: {e}")
        return

    scrape_time = os.getenv("SCRAPE_TIME", "12:00").split(":")
    dump_time = os.getenv("DUMP_TIME", "12:00").split(":")

    scheduler = AsyncIOScheduler()

    scheduler.add_job(
        start_scraping,
        trigger="cron",
        hour=int(scrape_time[0]),
        minute=int(scrape_time[1]),
    )

    scheduler.add_job(
        create_dump,
        trigger="cron",
        hour=int(dump_time[0]),
        minute=int(dump_time[1]),
    )

    scheduler.start()
    print(f"Планувальник запущено. Скрапінг: {scrape_time[0]}:{scrape_time[1]}")

    try:
        while True:
            await asyncio.sleep(3600)
    except (KeyboardInterrupt, SystemExit):
        print("Зупинка застосунку...")


if __name__ == "__main__":
    # asyncio.run(main_test())
    asyncio.run(main())
