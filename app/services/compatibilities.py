import asyncio
import os
import json
import aiohttp
from dotenv import load_dotenv
import ssl
import base64

from kerykeion.astrological_subject import AstrologicalSubject
from kerykeion.relationship_score import RelationshipScoreFactory

from app.utils.logger import logger

load_dotenv()

# GigaChat API
GIGACHAT_API_KEY = os.getenv("GIGACHAT_TOKEN")
GIGACHAT_URL = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
GIGACHAT_AUTH_URL = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"

# Координаты Москвы (используются для всех пользователей)
MOSCOW_LATITUDE = 55.7558
MOSCOW_LONGITUDE = 37.6173
MOSCOW_TIMEZONE = "Europe/Moscow"

# ---------- Геокодирование ----------
async def get_coordinates_from_nominatim(query: str):
    """
    Возвращает координаты Москвы для всех пользователей.
    Город, указанный пользователем, логируется но не влияет на расчеты.
    """
    logger.info(f"Пользователь указал город: '{query}'. Используются координаты Москвы.")
    return MOSCOW_LATITUDE, MOSCOW_LONGITUDE, MOSCOW_TIMEZONE

# ---------- GigaChat Summarizer ----------
GIGACHAT_PROMPTS = {
    "business": (
        "Проанализируй следующий астрологический текст и на его основе **составь связный, аналитический текст объемом 15–20 предложений**.\n"
        "Синтезируй и интерпретируй только ту информацию, которая касается **профессиональной сферы, карьерных перспектив, стиля работы, отношения к труду, лидерских качеств и взаимодействия с коллегами**.\n"
        "Текст должен быть **интерпретацией**, раскрывающей общую картину, а не просто списком черт. \n"
        "Тон — **уверенный, вдохновляющий, конструктивный.** Избегай сложных астрологических терминов. \n\n"
    ),
    "friendship": (
        "Проанализируй следующий астрологический текст и **составь связный и глубокий аналитический текст объемом 15–20 предложений**.\n"
        "Интерпретируй и синтезируй только ту информацию, которая касается **дружбы, общения, социальных связей, подхода к людям и динамики их взаимодействия**.\n"
        "Текст должен **раскрывать тему эмоциональной и интеллектуальной близости**, быть целостным, а не списком характеристик.\n"
        "Тон — **теплый, дружелюбный и проницательный**. Избегай астрологических терминов. \n\n"
    ),
    "relationship": (
        "Прочитай следующий астрологический текст и **составь цельный, красивый текст объемом 15–20 предложений**.\n"
        "Синтезируй и интерпретируй только информацию, касающуюся **романтических предпочтений, сексуальности, чувственности, эмоциональной совместимости** и динамики пары.\n"
        "Текст должен быть **связной романтической историей**, а не сухим перечислением черт.\n"
        "Тон — **романтичный, тактичный, сфокусированный на гармонии и притяжении**, без вульгарности. Пиши понятно и красиво. \n\n"
    ),
    "thelayout": (
        "Проанализируй следующий астрологический текст и ответь на пользовательский вопрос, используя информацию из текста\n"
        "Сократи ответ до 10-15 предложений, сохраняя при этом поддерживающий, эмпатичный и немного таинственный тон, подходящий для астрологического анализа.\n\n"
        "Анализ текста:\n"
        "Основная суть/тема:** Четко определи главную мысль или тему текста, связанную с пользовательским вопросом\n"
        "Важные детали и нюансы:** Выдели все значимые факты, характеристики, события или элементы из текста, которые релевантны для ответа на вопрос\n"
        "Потенциальные интерпретации/выводы:** Какие выводы или интерпретации можно сделать из предоставленной информации в контексте вопроса? Есть ли скрытые смыслы или подтекст?\n"
        "Связи и взаимозависимости:** Если текст содержит несколько элементов, покажи, как они связаны друг с другом и с пользовательским вопросом\n\n"
        "Астрологический текст для анализа:"
    )
}

async def get_gigachat_access_token():
    """Получить Access Token для GigaChat API"""
    try:
        headers = {
            "Authorization": f"Basic {GIGACHAT_API_KEY}",
            "RqUID": "bd973e5f-9863-4547-9101-331906390e14",
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json"
        }
        
        payload = {
            "scope": "GIGACHAT_API_PERS"
        }
        
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        
        async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
            async with session.post(GIGACHAT_AUTH_URL, headers=headers, data=payload, ssl=ssl_context, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get("access_token")
                else:
                    text = await resp.text()
                    logger.error(f"Ошибка при получении токена GigaChat: {resp.status} - {text}")
                    return None
    except Exception as e:
        logger.error(f"Ошибка при авторизации в GigaChat: {e}")
        return None

async def summarize_text(text: str, category: str) -> str:
    prompt = GIGACHAT_PROMPTS.get(category, "Сделай краткий анализ:\n\n") + text

    # Получаем Access Token
    access_token = await get_gigachat_access_token()
    if not access_token:
        logger.error("Не удалось получить Access Token для GigaChat")
        return "⚠️ Ошибка авторизации в GigaChat."

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "GigaChat-2",
        "messages": [
            {"role": "system", "content": "Ты — помощник, который кратко и понятно анализирует астрологические тексты."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 800,
    }

    try:
        # Создаем SSL контекст без проверки сертификата (для self-signed сертификатов GigaChat)
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        
        async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
            async with session.post(GIGACHAT_URL, headers=headers, json=payload, ssl=ssl_context, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                if resp.status != 200:
                    text = await resp.text()
                    raise RuntimeError(f"GigaChat API Error {resp.status}: {text}")
                data = await resp.json()
                return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        logger.error(f"Ошибка при обращении к GigaChat: {e}")
        return "⚠️ Произошла ошибка при анализе текста."

# ---------- Астрологический субъект ----------
async def create_subject(name, birthdate, city_name):
    latitude, longitude, timezone = await get_coordinates_from_nominatim(city_name)

    if latitude is None or longitude is None or timezone is None:
        raise ValueError(
            f"Не удалось определить координаты или часовой пояс для '{city_name}'. "
            f"Пожалуйста, убедитесь, что вы указали правильное название города."
        )

    return AstrologicalSubject(
        name=name,
        year=birthdate.year, month=birthdate.month, day=birthdate.day,
        hour=birthdate.hour, minute=birthdate.minute,
        lng=longitude, lat=latitude, tz_str=timezone
    )

# ---------- Совместимость ----------
async def format_score(score, category: str):
    description_obj = score.get_relationship_score()

    if hasattr(description_obj, 'text') and description_obj.text:
        description_text = description_obj.text
    else:
        description_text = str(description_obj)
        logger.warning(f"RelationshipScoreModel не содержит 'text'. Используется str(): {description_text}")

    summary = await summarize_text(description_text, category)

    harmonious = getattr(score, 'harmonious_aspects', 5)
    disharmonious = getattr(score, 'disharmonious_aspects', 3)

    result = summary + "\n\n"

    if harmonious > disharmonious + 2:
        result += "❤️ Отличная совместимость!"
        photo = "https://stihi.ru/pics/2020/09/04/7745.jpg"
    elif disharmonious > harmonious + 2:
        result += "‼️ Есть риск конфликтов."
        photo = "https://wp-media.familytoday.com/2017/01/featuredImageId30565.jpg"
    else:
        result += "💖 Сбалансированная совместимость."
        photo = "https://news.store.rambler.ru/img/ead50933e571c60263f8c348e9a4468c"

    return result, photo

# ---------- Обёртки для разных типов совместимости ----------
async def business_compatibility(user, partner):
    subject1 = await create_subject(user['name'], user['birthdate'], user['city'])
    subject2 = await create_subject(partner['name'], partner['birthdate'], partner['city'])
    score = RelationshipScoreFactory(subject1, subject2)
    return await format_score(score, "business")

async def friendship_compatibility(user, partner):
    subject1 = await create_subject(user['name'], user['birthdate'], user['city'])
    subject2 = await create_subject(partner['name'], partner['birthdate'], partner['city'])
    score = RelationshipScoreFactory(subject1, subject2)
    return await format_score(score, "friendship")

async def relationship_compatibility(user, partner):
    subject1 = await create_subject(user['name'], user['birthdate'], user['city'])
    subject2 = await create_subject(partner['name'], partner['birthdate'], partner['city'])
    score = RelationshipScoreFactory(subject1, subject2)
    return await format_score(score, "relationship")

async def thelayout_compatibility(user, partner):
    subject1 = await create_subject(user['name'], user['birthdate'], user['city'])
    subject2 = await create_subject(partner['name'], partner['birthdate'], partner['city'])
    score = RelationshipScoreFactory(subject1, subject2)
    return await format_score(score, "thelayout")
