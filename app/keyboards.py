from aiogram.types import (ReplyKeyboardMarkup, KeyboardButton,
                           InlineKeyboardMarkup, InlineKeyboardButton)

main = ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="🤵 Мужчина")],
        [KeyboardButton(text="👩 Женщина")]],
        resize_keyboard=True)

categories = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='❤️ Отношения', callback_data='relationship')],
    [InlineKeyboardButton(text='🫂 Дружба', callback_data='friendship'),
     InlineKeyboardButton(text='💼 Работа', callback_data='business')]])

bots = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Астро Тиндер', url='https://t.me/AstroVinci_bot')]])
    # [InlineKeyboardButton(text='Астро Аноним', url='https://t.me/AstroAnonim_bot')])
