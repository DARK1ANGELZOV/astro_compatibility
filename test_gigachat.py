import asyncio
import aiohttp
import ssl
import os
from dotenv import load_dotenv

load_dotenv()

GIGACHAT_TOKEN = os.getenv("GIGACHAT_TOKEN")
GIGACHAT_URL = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"

async def test_gigachat():
    if not GIGACHAT_TOKEN:
        print("❌ GIGACHAT_TOKEN не найден в .env")
        return
    
    print(f"🔍 Используем токен: {GIGACHAT_TOKEN[:20]}...")
    print(f"🔗 Эндпоинт: {GIGACHAT_URL}")
    print(f"📋 Полный токен: {GIGACHAT_TOKEN}")
    
    # Пробуем разные варианты авторизации
    headers_variants = [
        {
            "Authorization": f"Bearer {GIGACHAT_TOKEN}",
            "Content-Type": "application/json"
        },
        {
            "Authorization": GIGACHAT_TOKEN,
            "Content-Type": "application/json"
        },
        {
            "X-API-Key": GIGACHAT_TOKEN,
            "Content-Type": "application/json"
        }
    ]
    
    headers = headers_variants[0]  # Начнем с первого варианта
    
    payload = {
        "model": "GigaChat-2",
        "messages": [
            {"role": "user", "content": "Привет! Кто ты?"}
        ],
        "temperature": 0.7,
        "max_tokens": 200,
    }
    
    try:
        # Создаем SSL контекст без проверки сертификата
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        
        print("\n⏳ Отправляю запрос к GigaChat...")
        
        async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
            async with session.post(GIGACHAT_URL, headers=headers, json=payload, ssl=ssl_context, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                print(f"📊 Статус ответа: {resp.status}")
                
                if resp.status == 200:
                    data = await resp.json()
                    answer = data["choices"][0]["message"]["content"]
                    print(f"\n✅ Успешный ответ от GigaChat:")
                    print(f"{answer}")
                else:
                    text = await resp.text()
                    print(f"\n❌ Ошибка API:")
                    print(f"Статус: {resp.status}")
                    print(f"Ответ: {text}")
    
    except Exception as e:
        print(f"\n❌ Ошибка подключения:")
        print(f"{type(e).__name__}: {e}")

if __name__ == "__main__":
    asyncio.run(test_gigachat())
