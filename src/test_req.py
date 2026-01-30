import os
import asyncio
import httpx
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy.dialects.postgresql import insert

load_dotenv()

API_KEY = os.getenv("AUTO_RIA_API_KEY")
BASE_SEARCH_API = "https://developers.ria.com/auto/search"
BASE_DETAILS_API = "https://developers.ria.com/auto/info"

sem = asyncio.Semaphore(1)

async def fetch_details(client, auto_id):
    async with sem:
        try:
            await asyncio.sleep(1.1) 
            
            params = {"api_key": API_KEY, "auto_id": auto_id}
            resp = await client.get(BASE_DETAILS_API, params=params, timeout=15)
            
            if resp.status_code == 429:
                print(f"429 Too Many Requests")

            resp.raise_for_status()
            data = resp.json()

            auto_data = data.get("autoData", {})
            photo_data = data.get("photoData", {})
            user_phone = data.get("userPhoneData", {})

            return {
                "url": f"https://auto.ria.com{data.get('linkToView')}",
                "title": data.get("title"),
                "price_usd": int(data.get("USD", 0)),
                "odometer": int(auto_data.get("raceInt", 0)) * 1000,
                "username": str(data.get("userId", "Продавець")),
                "phone_number": user_phone.get("phone", "0"),
                "image_url": photo_data.get("seoLinkM", ""),
                "images_count": int(photo_data.get("count", 0)),
                "car_number": data.get("plateNumber", ""),
                "car_vin": data.get("VIN", ""),
                "datetime_found": datetime.utcnow()
            }
        except Exception as e:
            print(f"Помилка збору деталей ID {auto_id}: {e}")
            return None

async def start_scraping():
    if not API_KEY:
        print("Помилка: API_KEY не вказано.")
        return

    async with httpx.AsyncClient(headers={"User-Agent": "Mozilla/5.0"}) as client:
        page = 0
        total_collected = 0
        
        while True:
            print(f"\n--- 📡 ЗАПИТ СТОРІНКИ №{page} ---")
            
            search_params = {
                "api_key": API_KEY,
                "countpage": 1,
                "searchType": 4,
                "page": page
            }
            
            try:
                search_resp = await client.get(BASE_SEARCH_API, params=search_params)
                search_resp.raise_for_status()
                search_data = search_resp.json()
                
                ids = search_data.get("result", {}).get("search_result", {}).get("ids", [])
                
                if not ids:
                    print("Сторінки закінчилися. Скрапінг завершено.")
                    break

                print(f"Знайдено {len(ids)} ID на сторінці. Починаємо збір деталей...")

                tasks = [fetch_details(client, auto_id) for auto_id in ids]
                results = await asyncio.gather(*tasks)
                
                for car in results:
                    if car:
                        total_collected += 1
                        print(f"#{total_collected} | {car['title']} | {car['price_usd']}$ | VIN: {car['car_vin'] or 'Н/Д'}")
                        print(f"   └─ URL: {car['url']} | Odo: {car['odometer']} км | Phone: {car['phone_number']}")

                print(f"📊 Разом зібрано: {total_collected}")
                
                page += 1 
                
                # Тимчасовий обмежувач для тестів
                if page >= 3: break 

            except Exception as e:
                print(f"❌ Критична помилка на сторінці {page}: {e}")
                break

        print(f"\n🚀 ТЕСТОВИЙ ЗБІР ЗАВЕРШЕНО. Всього знайдено: {total_collected}")

if __name__ == "__main__":
    asyncio.run(start_scraping())