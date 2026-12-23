import random

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

import db
import keyboards as kb
from handlers.common import show, user_of

router = Router()

# Экран выбора категории
async def categories_screen(target, state: FSMContext):
    await state.clear()
    cats = db.get_categories(only_with_questions=True)
    if not cats:
        await show(target, "Пока нет ни одной категории с вопросами.", kb.back_to_menu())
        return
    await show(target, "Выбери категорию:", kb.categories_kb(cats))

@router.message(Command("quiz"))
async def cmd_quiz(message: Message, state: FSMContext):
    await categories_screen(message, state)

@router.callback_query(F.data == "menu:quiz")
async def cb_quiz(call: CallbackQuery, state: FSMContext):
    await categories_screen(call, state)

# Старт игры
@router.callback_query(F.data.startswith("cat:"))
async def cb_category(call: CallbackQuery, state: FSMContext):
    category_id = int(call.data.split(":")[1])
    ids = db.pick_random_questions(category_id)
    if not ids:
        await call.answer("В этой категории нет вопросов", show_alert=True)
        return
    await state.set_data({"category_id": category_id, "question_ids": ids, "index": 0, "score": 0})
    await send_question(call.message, state)
    await call.answer()

# Отправляет новое сообщение с вопросом
async def send_question(message: Message, state: FSMContext):
    data = await state.get_data()
    qid = data["question_ids"][data["index"]]
    question = db.get_question(qid)
    category = db.get_category(data["category_id"])
    answers = list(db.get_answers(qid))
    random.shuffle(answers)
    await state.update_data(current=qid)
    text = f"Вопрос {data['index'] + 1} из {len(data['question_ids'])} · {category['name']}\n\n{question['text']}"
    await message.answer(text, reply_markup=kb.answers_kb(answers))

# Проверка ответа
@router.callback_query(F.data.startswith("ans:"))
async def cb_answer(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    if "current" not in data:
        await call.answer("Эта викторина уже закончена. Начните новую: /quiz", show_alert=True)
        return

    answer_id = int(call.data.split(":")[1])
    answers = db.get_answers(data["current"])
    chosen = next((a for a in answers if a["id"] == answer_id), None)
    if chosen is None:
        await call.answer("Это кнопка от прошлого вопроса", show_alert=True)
        return
    right = next(a for a in answers if a["is_correct"])

    score = data["score"] + (1 if chosen["is_correct"] else 0)
    if chosen["is_correct"]:
        verdict = "Верно! ✅"
    else:
        verdict = f"Неверно ❌\nПравильный ответ: {right['text']}"

    # Заменяет вопрос на итог ответа
    await call.message.edit_text(f"{call.message.text}\n\nВаш ответ: {chosen['text']}\n{verdict}")
    await call.answer()

    index = data["index"] + 1
    await state.update_data(score=score, index=index)
    if index < len(data["question_ids"]):
        await send_question(call.message, state)
    else:
        await finish(call, state, score, len(data["question_ids"]), data["category_id"])

# Конец игры
async def finish(call: CallbackQuery, state: FSMContext, score, total, category_id):
    u = user_of(call)
    user_id = db.upsert_user(u.id, u.username, u.first_name)
    db.save_result(user_id, score, total)
    category = db.get_category(category_id)
    await state.clear()
    text = (
        "Викторина завершена!\n"
        f"Категория: {category['name']}\n"
        f"Ваш результат: {score} из {total}"
    )
    await call.message.answer(text, reply_markup=kb.after_quiz())