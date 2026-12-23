from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, Message

async def show(target, text, kb=None):
    if isinstance(target, CallbackQuery):
        try:
            await target.message.edit_text(text, reply_markup=kb)
        except TelegramBadRequest:
            await target.message.answer(text, reply_markup=kb)
        await target.answer()
    else:
        await target.answer(text, reply_markup=kb)

def user_of(target):
    return target.from_user