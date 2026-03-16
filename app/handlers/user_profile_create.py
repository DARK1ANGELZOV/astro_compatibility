from datetime import datetime

from aiogram import F, Router
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import Message, ReplyKeyboardRemove

import app.keyboards as kb
from app.database.requests import add_user, get_user_by_tg_id, async_session, select, User
from app.utils.constants import GENDERS, REVERSE_GENDERS
from app.utils.fstate import update_nested
from app.utils.logger import logger


class UserProfileStates(StatesGroup):
    gender = State()
    name = State()
    birthdate = State()
    time = State() # Это состояние, кажется, не используется в текущем flow. Возможно, его можно удалить или использовать для времени рождения.
    city = State() # Будет хранить "Город, Страна"
    question = State()
    waiting_compatibility_click = State()


router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    tg_id = message.from_user.id
    user = await get_user_by_tg_id(tg_id)
    
    # Проверяем полностью ли заполнена анкета
    if user and user.name and user.gender is not None and user.birthdate and user.city:
        await message.answer(f"Ваша анкета:\n"
                             f"Имя: {user.name}\n"
                             f"Пол: {GENDERS[user.gender]}\n"
                             f"Дата рождения: {str(user.birthdate)[:-9]}\n"
                             f"Город рождения: {user.city}") # user.city теперь содержит "Город"
        await message.answer('Выберите сферу, в которой хотите проверить совместимость',
                             reply_markup=kb.categories)
        await state.set_state(UserProfileStates.waiting_compatibility_click)
        return
    else:
        # Если пользователь есть, но анкета не заполнена
        if user:
            await message.answer("Ваша анкета не заполнена. Давайте завершим регистрацию!")
        
        await message.answer("Попробуйте и других наших ботов!", reply_markup=kb.bots)
        await message.answer("Привет! Какой у вас пол?", reply_markup=kb.main)
        await state.set_state(UserProfileStates.gender)


@router.message(F.photo)
async def get_photo(message: Message):
    await message.reply(f'ID:`{message.photo[-1].file_id}`\n\n')


@router.message(UserProfileStates.gender)
async def input_user_gender(message: Message, state: FSMContext):
    if message.text not in ["🤵 Мужчина", "👩 Женщина"]:
        return await message.answer("Выберите '🤵 Мужчина' или '👩 Женщина'.")
    await update_nested(state, "user", "gender", message.text)
    await message.answer("Как вас зовут?", reply_markup=ReplyKeyboardRemove())
    await state.set_state(UserProfileStates.name)


@router.message(UserProfileStates.name)
async def input_user_name(message: Message, state: FSMContext):
    await update_nested(state, "user", "name", message.text)
    await message.answer("Введите дату рождения (ДД.ММ.ГГГГ):")
    await state.set_state(UserProfileStates.birthdate)


@router.message(UserProfileStates.birthdate)
async def input_user_birthdate(message: Message, state: FSMContext):
    try:
        date_part = datetime.strptime(message.text, "%d.%m.%Y").date()
        time_part = datetime.strptime("12:00", "%H:%M").time() # Время по умолчанию 12:00
        birthdate = datetime.combine(date_part, time_part)

        if not (1900 <= birthdate.year <= datetime.now().year):
            raise ValueError("Нереальный год рождения.")
        if birthdate > datetime.now():
            raise ValueError("Дата не может быть в будущем.")

        await update_nested(state, "user", "birthdate", birthdate)
        # Изменено сообщение для запроса только города
        await message.answer("В каком городе вы родились?") # Изменено здесь
        await state.set_state(UserProfileStates.city)
    except Exception:
        await message.answer("Неверная дата. Убедитесь, что формат ДД.ММ.ГГГГ и дата реальна.")


@router.message(UserProfileStates.city)
async def input_user_city(message: Message, state: FSMContext):
    # Сохраняем введенную строку "Город" целиком
    await update_nested(state, "user", "city", message.text)

    data = await state.get_data()
    # Обработка формата
    gender_text = data['user'].get('gender')
    gender_code = REVERSE_GENDERS.get(gender_text)

    data['user']['gender'] = gender_code
    data['user']['tg_id'] = message.from_user.id

    # Здесь важно убедиться, что add_user может принять строку для 'city'
    # Если база данных ожидает только город, то нужно будет парсить здесь
    # и передавать только город в базу, а код страны хранить отдельно или не хранить.
    # Но так как ты сказал "записывалось код страны в переменную country_code.
    # Так же важно, чтобы город и Страну записывалось в бд в столбец city"
    # Мы сохраняем всю строку.
    await add_user(data['user']['tg_id'], data['user'])

    profile = (
        f"📜 Вот ваша анкета:\n"
        f"Имя: {data['user']['name']}\n"
        f"Пол: {GENDERS[data['user']['gender']]}\n"
        f"Дата рождения: {str(data['user']['birthdate'])[:-9]}\n"
        f"Город рождения: {data['user']['city']}\n\n" # Отображаем только город
    )
    logger.info(f"Пользователь зарегистрирован: tg_id={message.from_user.id}, поля заполнены.")


    choose_category = 'Выберите сферу, в которой хотите проверить совместимость'
    await message.answer(profile + choose_category, reply_markup=kb.categories)
    await state.set_state(UserProfileStates.waiting_compatibility_click)


@router.message(Command("replace"))
async def cmd_replace(message: Message, state: FSMContext):
    try:
        tg_id = message.from_user.id

        async with async_session() as session:
            # Получаем пользователя
            user = await session.scalar(select(User).where(User.tg_id == tg_id))

            if not user:
                await message.answer("У вас ещё нет анкеты. Начните с команды /start.")
                return

            # Удаляем пользователя из БД
            await session.delete(user)
            await session.commit()

        # Очищаем FSM-состояние
        await state.clear()

        # Предлагаем начать анкету заново
        await message.answer("😅 Обновляем анкету ")
        await message.answer("Какой у вас пол?", reply_markup=kb.main)
        await state.set_state(UserProfileStates.gender)

    except Exception as e:
        print(f"Ошибка в /replace: {e}")
        await message.answer("⚠️ Произошла ошибка при удалении анкеты. Попробуйте снова.")