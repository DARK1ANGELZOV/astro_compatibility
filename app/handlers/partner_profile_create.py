from datetime import datetime
from aiogram import F, Router
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

import app.keyboards as kb
from app.database.requests import get_user_by_tg_id
from app.utils.fstate import update_nested
from app.utils.constants import REVERSE_GENDERS
from app.services.compatibilities import (
    business_compatibility,
    friendship_compatibility,
    relationship_compatibility
)
from app.utils.logger import logger

router = Router()

CATEGORY_HANDLERS = {
    "relationship": relationship_compatibility,
    "business": business_compatibility,
    "friendship": friendship_compatibility
}


class PartnerProfileStates(StatesGroup):
    gender = State()
    name = State()
    birthdate = State()
    city = State()
    question = State()


@router.callback_query(F.data.in_(CATEGORY_HANDLERS.keys()))
async def start_partner_profile(callback: CallbackQuery, state: FSMContext):
    await state.update_data(category=callback.data)

    if callback.data == "relationship":
        user = await get_user_by_tg_id(callback.from_user.id)
        if not user:
            await callback.message.answer(
                "Ваш профиль не найден. Пожалуйста, создайте его командой /start."
            )
            return

        partner_gender = "👩 Женщина" if user.gender == "m" else "🤵 Мужчина"
        await update_nested(state, "partner", "gender", partner_gender)
        await callback.message.answer(
            "Как зовут второго человека?",
            reply_markup=ReplyKeyboardRemove()
        )
        await state.set_state(PartnerProfileStates.name)
    else:
        await callback.message.answer(
            "Выберите пол второго человека:",
            reply_markup=kb.main
        )
        await state.set_state(PartnerProfileStates.gender)


@router.message(PartnerProfileStates.gender, F.text.in_(["🤵 Мужчина", "👩 Женщина"]))
async def handle_partner_gender(message: Message, state: FSMContext):
    await update_nested(state, "partner", "gender", message.text)
    await message.answer(
        "Как зовут второго человека?",
        reply_markup=ReplyKeyboardRemove()
    )
    await state.set_state(PartnerProfileStates.name)


@router.message(PartnerProfileStates.name)
async def input_partner_name(message: Message, state: FSMContext):
    await update_nested(state, "partner", "name", message.text)
    await message.answer(
        "Введите дату рождения (ДД.ММ.ГГГГ):",
        reply_markup=ReplyKeyboardRemove()
    )
    await state.set_state(PartnerProfileStates.birthdate)


@router.message(PartnerProfileStates.birthdate)
async def input_partner_birthdate(message: Message, state: FSMContext):
    try:
        date_part = datetime.strptime(message.text, "%d.%m.%Y").date()
        time_part = datetime.strptime("12:00", "%H:%M").time()
        birthdate = datetime.combine(date_part, time_part)

        if not (1900 <= birthdate.year <= datetime.now().year):
            raise ValueError("Нереальный год рождения.")
        if birthdate > datetime.now():
            raise ValueError("Дата не может быть в будущем.")

        await update_nested(state, "partner", "birthdate", birthdate)
        await message.answer(
            "Введите город рождения второго человека:",
            reply_markup=ReplyKeyboardRemove()
        )
        await state.set_state(PartnerProfileStates.city)
    except Exception:
        await message.answer(
            "Неверная дата. Убедитесь, что формат ДД.ММ.ГГГГ и дата реальна.",
            reply_markup=ReplyKeyboardRemove()
        )


@router.message(PartnerProfileStates.city)
async def input_partner_city(message: Message, state: FSMContext):
    await update_nested(state, "partner", "city", message.text)
    data = await state.get_data()

    try:
        partner = data["partner"]
        user = await get_user_by_tg_id(message.from_user.id)
        if not user:
            await message.answer(
                "Ваш профиль не найден. Пожалуйста, создайте его командой /start.",
                reply_markup=ReplyKeyboardRemove()
            )
            return

        gender_text = partner.get("gender")
        gender_code = REVERSE_GENDERS.get(gender_text)
        partner["gender"] = gender_code

        category = data.get("category", "")
        handler = CATEGORY_HANDLERS.get(category)
        if not handler:
            await message.answer(
                "Неизвестная категория совместимости.",
                reply_markup=ReplyKeyboardRemove()
            )
            return

        # Уведомление пользователю о старте расчета
        await message.answer(
            "Данные приняты, расчитываем уже. Просим вас подождать некоторое время!",
            reply_markup=ReplyKeyboardRemove()
        )

        # Расчет совместимости
        compatibility_text, photo_url = await handler(partner, {
            "name": user.name,
            "gender": user.gender,
            "birthdate": user.birthdate,
            "city": user.city
        })

        await message.answer(compatibility_text)
        if photo_url:
            await message.answer_photo(photo_url)

        await message.answer(
            "Попробуйте и других наших ботов!",
            reply_markup=kb.bots
        )
        await message.answer(
            "Хотите попробовать другую сферу?",
            reply_markup=kb.categories
        )
        await state.clear()

    except ValueError as ve:
        logger.error(f"Ошибка при расчёте совместимости: {ve}")
        await message.answer(
            f"Произошла ошибка при поиске города: {ve}. Пожалуйста, попробуйте ещё раз.",
            reply_markup=ReplyKeyboardRemove()
        )
        await state.set_state(PartnerProfileStates.city)
    except Exception as e:
        logger.error(f"Неизвестная ошибка при расчёте совместимости: {e}")
        await message.answer(
            "Произошла неизвестная ошибка. Попробуйте ещё раз позже.",
            reply_markup=ReplyKeyboardRemove()
        )
