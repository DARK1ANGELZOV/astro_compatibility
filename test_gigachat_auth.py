import asyncio
import aiohttp
import ssl
import os
from dotenv import load_dotenv

load_dotenv()

GIGACHAT_TOKEN = os.getenv("GIGACHAT_TOKEN")

async def get_gigachat_access_token():
    """Получить Access Token через авторизацию"""
    
    if not GIGACHAT_TOKEN:
        print("❌ GIGACHAT_TOKEN не найден в .env")
        return None
    
    print(f"🔍 Используем Authorization Key: {GIGACHAT_TOKEN[:20]}...")
    
    headers = {
        "Authorization": f"Basic {GIGACHAT_TOKEN}",
        "RqUID": "bd973e5f-9863-4547-9101-331906390e14",
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json"
    }
    
    payload = {
        "scope": "GIGACHAT_API_PERS"
    }
    
    url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
    
    try:
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        
        print(f"\n⏳ Запрашиваем Access Token...")
        print(f"🔗 URL: {url}")
        
        async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
            async with session.post(url, headers=headers, data=payload, ssl=ssl_context, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                print(f"📊 Статус: {resp.status}")
                
                if resp.status == 200:
                    data = await resp.json()
                    access_token = data.get("access_token")
                    print(f"\n✅ Успешно получили Access Token:")
                    print(f"Access Token: {access_token[:20]}...")
                    return access_token
                else:
                    text = await resp.text()
                    print(f"\n❌ Ошибка при получении токена:")
                    print(f"Статус: {resp.status}")
                    print(f"Ответ: {text}")
                    return None
    
    except Exception as e:
        print(f"\n❌ Ошибка подключения:")
        print(f"{type(e).__name__}: {e}")
        return None

async def test_with_access_token(access_token):
    """Тестируем запрос с полученным Access Token"""
    
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "GigaChat-2",
        "messages": [
            {"role": "user", "content": "Привет! Кто ты?"}
        ],
        "temperature": 0.7,
        "max_tokens": 200,
    }
    
    url = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
    
    try:
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        
        print(f"\n⏳ Отправляю запрос к GigaChat...")
        
        async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
            async with session.post(url, headers=headers, json=payload, ssl=ssl_context, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                print(f"📊 Статус ответа: {resp.status}")
                
                if resp.status == 200:
                    data = await resp.json()
                    answer = data["choices"][0]["message"]["content"]
                    print(f"\n✅ Успешный ответ от GigaChat:")
                    print(f"{answer}")
                    return True
                else:
                    text = await resp.text()
                    print(f"\n❌ Ошибка API:")
                    print(f"Статус: {resp.status}")
                    print(f"Ответ: {text}")
                    return False
    
    except Exception as e:
        print(f"\n❌ Ошибка подключения:")
        print(f"{type(e).__name__}: {e}")
        return False

async def main():
    print("=" * 60)
    print("Тест GigaChat API с правильной авторизацией")
    print("=" * 60)
    
    # Шаг 1: Получаем Access Token
    access_token = await get_gigachat_access_token()
    
    if access_token:
        # Шаг 2: Используем Access Token для отправки запроса
        success = await test_with_access_token(access_token)
        if success:
            print("\n✅ Всё работает!")
    else:
        print("\n❌ Не удалось получить Access Token")

if __name__ == "__main__":
    asyncio.run(main())
