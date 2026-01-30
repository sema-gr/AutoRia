import os
import asyncio
import httpx
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy.dialects.postgresql import insert

from src.database import AsyncSessionLocal
from src.models import AutoRiaCar

load_dotenv()

API_KEY = os.getenv("AUTO_RIA_API_KEY")
BASE_SEARCH_API = "https://developers.ria.com/auto/search"
BASE_DETAILS_API = "https://developers.ria.com/auto/info"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
}

sem = asyncio.Semaphore(1)

async def fetch_details(client, auto_id: int):
    async with sem:
        try:
            await asyncio.sleep(1.2)
            
            params = {"api_key": API_KEY, "auto_id": auto_id}
            resp = await client.get(BASE_DETAILS_API, params=params, timeout=15)
            
            if resp.status_code == 429:
                print(f"429 Too Many Requests. Спимо 10 сек (ID: {auto_id})")
                

            resp.raise_for_status()
            data = resp.json()

            auto_info = data.get("autoData", {})
            photo_info = data.get("photoData", {})
            user_phone = data.get("userPhoneData", {})
            phone_str = "0" + "".join(filter(str.isdigit, user_phone.get("phone", "0")))
            phone_int = int(phone_str) if phone_str else 0

            return {
                "url": f"https://auto.ria.com{data.get('linkToView')}",
                "title": data.get("title", f"Auto ID: {auto_id}"),
                "price_usd": int(data.get("USD", 0)),
                "odometer": int(auto_info.get("raceInt", 0)) * 1000,
                "username": str(data.get("userId", "Продавець")),
                "phone_number": phone_int,
                "image_url": photo_info.get("seoLinkM", ""),
                "images_count": int(photo_info.get("count", 0)),
                "car_number": data.get("plateNumber", ""),
                "car_vin": data.get("VIN", ""),
                "datetime_found": datetime.utcnow()
            }
        except Exception as e:
            print(f"Помилка збору деталей ID {auto_id}: {e}")
            return None

async def start_scraping():
    if not API_KEY:
        raise RuntimeError("API_KEY не знайдений у файлі .env")

    async with httpx.AsyncClient(headers=HEADERS) as client:
        page = 0
        total_collected = 0
        
        while True:
            print(f"\n--- ЗАПИТ СТОРІНКИ ПОШУКУ №{page} ---")
            
            search_params = {
                "api_key": API_KEY,
                "countpage": 1,
                "page": page,
            }
            
            try:
                search_resp = await client.get(BASE_SEARCH_API, params=search_params, timeout=15)
                search_resp.raise_for_status()
                search_data = search_resp.json()
                
                ids = search_data.get("result", {}).get("search_result", {}).get("ids", [])
                
                if not ids:
                    print("Сторінки закінчилися або оголошень більше немає.")
                    break

                print(f"Знайдено {len(ids)} ID на сторінці. Починаємо детальний збір...")

                tasks = [fetch_details(client, auto_id) for auto_id in ids]
                page_cars = await asyncio.gather(*tasks)
                
                valid_cars = [car for car in page_cars if car]

                if valid_cars:
                    async with AsyncSessionLocal() as session:
                        for car_data in valid_cars:
                            total_collected += 1
                            print(f"#{total_collected} | {car_data['title']} | {car_data['price_usd']}$ | VIN: {car_data['car_vin'] or 'Н/Д'}")
                            print(f"#{total_collected} | {car_data['phone_number']} | {car_data['odometer']}$ | Image: {car_data['image_url']}")
                            
                            stmt = insert(AutoRiaCar).values(**car_data)
                            stmt = stmt.on_conflict_do_nothing(index_elements=['url'])
                            await session.execute(stmt)
                        
                        await session.commit()
                    print(f"Сторінка {page} оброблена та збережена.")
                
                page += 1 

                # if page > 1: break

            except Exception as e:
                print(f"Критична помилка на сторінці {page}: {e}")
                break

        print(f"\nСКРАПІНГ ЗАВЕРШЕНО. Всього оброблено: {total_collected}")
