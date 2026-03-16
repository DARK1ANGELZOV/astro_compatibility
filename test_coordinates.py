#!/usr/bin/env python3
import asyncio
from app.services.compatibilities import get_coordinates_from_nominatim

async def test():
    print("Тест функции get_coordinates_from_nominatim()...")
    
    # Тест с разными городами
    for city in ['Ульяновск', 'Москва', 'Казань', 'Любой город']:
        lat, lng, tz = await get_coordinates_from_nominatim(city)
        print(f"\nГород: {city}")
        print(f"Широта: {lat}")
        print(f"Долгота: {lng}")
        print(f"Часовой пояс: {tz}")
        
        # Проверка что всегда возвращаются координаты Москвы
        assert lat == 55.7558, f"Неверная широта: {lat}"
        assert lng == 37.6173, f"Неверная долгота: {lng}"
        assert tz == "Europe/Moscow", f"Неверный часовой пояс: {tz}"
    
    print("\n✅ Все тесты прошли успешно!")

if __name__ == "__main__":
    asyncio.run(test())
