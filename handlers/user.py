from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

import config
import db
import keyboards as kb
from handlers.common import show, user_of

router = Router()

HELP_TEXT = (
    "Правила викторины:\n"
    f"• Выберите категорию - бот задаст до {config.QUESTIONS_PER_QUIZ} вопросов.\n"
    "• У каждого вопроса 4 варианта ответа, правильный только один.\n"
    "• За каждый правильный ответ - 1 очко.\n"
    "• Очки со всех игр суммируются в таблице лидеров.\n\n"
    "Команды: /start, /quiz, /categories, /rating, /help"
)

# Главное меню
async def main_menu(target, state: FSMContext):
    await state.clear()
    u = user_of(target)
    db.upsert_user(u.id, u.username, u.first_name, is_admin=u.id in config.ADMIN_IDS)
    text = f"Привет, {u.first_name}! Я бот-викторина. Выбери действие:"
    await show(target, text, kb.main_menu(db.is_admin(u.id)))

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await main_menu(message, state)

@router.callback_query(F.data == "menu:main")
async def cb_main(call: CallbackQuery, state: FSMContext):
    await main_menu(call, state)

# Экран помощи
@router.message(Command("help"))
async def cmd_help(message: Message, state: FSMContext):
    await state.clear()
    await show(message, HELP_TEXT, kb.back_to_menu())

@router.callback_query(F.data == "menu:help")
async def cb_help(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await show(call, HELP_TEXT, kb.back_to_menu())

# Экран рейтинга
async def rating_screen(target, state: FSMContext):
    await state.clear()
    rows = db.get_leaderboard()
    if not rows:
        text = "Таблица лидеров пока пуста. Сыграйте первую викторину!"
    else:
        lines = ["Таблица лидеров", ""]
        for i, r in enumerate(rows, start=1):
            lines.append(f"{i}. {r['first_name'] or r['username'] or 'Игрок'} - {r['total_score']}")
        place = db.get_user_place(user_of(target).id)
        lines.append("")
        lines.append(f"Ваше место: {place[0]} - {place[1]} очков" if place else "Вы ещё не играли.")
        text = "\n".join(lines)
    await show(target, text, kb.back_to_menu())

@router.message(Command("rating"))
async def cmd_rating(message: Message, state: FSMContext):
    await rating_screen(message, state)

@router.callback_query(F.data == "menu:rating")
async def cb_rating(call: CallbackQuery, state: FSMContext):
    await rating_screen(call, state)

def plural_questions(n):
    if n % 10 == 1 and n % 100 != 11:
        return f"{n} вопрос"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return f"{n} вопроса"
    return f"{n} вопросов"

# Экран категорий
async def categories_info_screen(target, state: FSMContext):
    await state.clear()
    cats = db.get_categories()
    if not cats:
        text = "Пока нет ни одной категории."
    else:
        lines = ["Категории викторины:", ""]
        lines += [f"• {c['name']} - {plural_questions(c['q_count'])}" for c in cats]
        lines += ["", f"В одной игре - до {config.QUESTIONS_PER_QUIZ} случайных вопросов выбранной категории."]
        text = "\n".join(lines)
    await show(target, text, kb.categories_info())

@router.message(Command("categories"))
async def cmd_categories(message: Message, state: FSMContext):
    await categories_info_screen(message, state)

@router.callback_query(F.data == "menu:cats")
async def cb_categories(call: CallbackQuery, state: FSMContext):
    await categories_info_screen(call, state)