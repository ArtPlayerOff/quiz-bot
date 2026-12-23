from aiogram import F, Router
from aiogram.filters import BaseFilter, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

import db
import keyboards as kb
from handlers.common import show

router = Router()

class IsAdmin(BaseFilter):
    async def __call__(self, event) -> bool:
        return db.is_admin(event.from_user.id)

router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

TEXT = F.text, ~F.text.startswith("/")

class AddCategory(StatesGroup):
    name = State()

class RenameCategory(StatesGroup):
    name = State()

class AddQuestion(StatesGroup):
    text = State()
    answers = State()
    correct = State()

class EditQuestion(StatesGroup):
    text = State()

class EditAnswer(StatesGroup):
    text = State()

PANEL_TEXT = "Панель администратора."

# Текст вопроса и варианты ответа
def question_card(question_id):
    q = db.get_question(question_id)
    lines = [q["text"], ""]
    for a in db.get_answers(question_id):
        lines.append(("✅ " if a["is_correct"] else "• ") + a["text"])
    return "\n".join(lines)

# Экран администратора
@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext):
    await state.clear()
    await show(message, PANEL_TEXT, kb.admin_menu())

@router.callback_query(F.data == "menu:admin")
async def cb_admin(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await show(call, PANEL_TEXT, kb.admin_menu())

# Добавить категорию
@router.callback_query(F.data == "adm:add_cat")
async def add_cat_start(call: CallbackQuery, state: FSMContext):
    await state.set_state(AddCategory.name)
    await show(call, "Введите название новой категории:", kb.admin_back())

@router.message(AddCategory.name, *TEXT)
async def add_cat_name(message: Message, state: FSMContext):
    name = message.text.strip()
    cat_id = db.add_category(name)
    await state.clear()
    if cat_id is None:
        await message.answer("Такая категория уже есть.", reply_markup=kb.admin_menu())
    else:
        await message.answer(f"Категория «{name}» добавлена.", reply_markup=kb.admin_menu())

# Общий выбор категории
@router.callback_query(F.data.in_({"adm:add_q", "adm:edit_q", "adm:del_q", "adm:ren_cat", "adm:del_cat"}))
async def choose_category(call: CallbackQuery, state: FSMContext):
    mode = call.data.split(":")[1]
    cats = db.get_categories()
    if not cats:
        await show(call, "Сначала добавьте категорию.", kb.admin_back())
        return
    await show(call, "Выберите категорию:", kb.admin_categories(cats, mode))

@router.callback_query(F.data.startswith("admcat:"))
async def category_chosen(call: CallbackQuery, state: FSMContext):
    _, mode, cat_id = call.data.split(":")
    cat_id = int(cat_id)
    cat = db.get_category(cat_id)
    if cat is None:
        await show(call, "Такой категории уже нет.", kb.admin_menu())
        return

    if mode == "add_q":
        await state.set_data({"category_id": cat_id})
        await state.set_state(AddQuestion.text)
        await show(call, "Введите текст вопроса:", kb.admin_back())
    elif mode == "ren_cat":
        await state.set_data({"category_id": cat_id})
        await state.set_state(RenameCategory.name)
        await show(call, f"Текущее название: {cat['name']}\n\nВведите новое название:", kb.admin_back())
    elif mode == "del_cat":
        n = len(db.get_questions(cat_id))
        if n:
            await show(call, f"Категорию «{cat['name']}» нельзя удалить: в ней {n} вопр. "
                             "Сначала удалите вопросы.", kb.admin_menu())
        else:
            await show(call, f"Удалить пустую категорию «{cat['name']}»?", kb.confirm_delete(f"admcatdel:{cat_id}"))
    else:
        questions = db.get_questions(cat_id)
        if not questions:
            await show(call, "В этой категории пока нет вопросов.", kb.admin_back())
            return
        await show(call, "Выберите вопрос:", kb.admin_questions(questions, mode))

# Переименовать/удалить категорию
@router.message(RenameCategory.name, *TEXT)
async def rename_cat(message: Message, state: FSMContext):
    data = await state.get_data()
    ok = db.rename_category(data["category_id"], message.text)
    await state.clear()
    await message.answer("Категория переименована." if ok else "Такое название уже есть.",
                         reply_markup=kb.admin_menu())

@router.callback_query(F.data.startswith("admcatdel:"))
async def del_cat_confirm(call: CallbackQuery, state: FSMContext):
    ok = db.delete_category(int(call.data.split(":")[1]))
    await show(call, "Категория удалена." if ok else "Нельзя удалить: в категории есть вопросы.", kb.admin_menu())

# Добавить вопрос
@router.message(AddQuestion.text, *TEXT)
async def add_q_text(message: Message, state: FSMContext):
    await state.update_data(text=message.text.strip())
    await state.set_state(AddQuestion.answers)
    await message.answer("Введите 4 варианта ответа, каждый с новой строки:", reply_markup=kb.admin_back())

@router.message(AddQuestion.answers, *TEXT)
async def add_q_answers(message: Message, state: FSMContext):
    lines = [x.strip() for x in message.text.split("\n") if x.strip()]
    if len(lines) != 4:
        await message.answer(f"Нужно ровно 4 варианта, вы прислали {len(lines)}. Попробуйте ещё раз.")
        return
    await state.update_data(answers=lines)
    await state.set_state(AddQuestion.correct)
    await message.answer("Введите номер правильного ответа (от 1 до 4):", reply_markup=kb.admin_back())

@router.message(AddQuestion.correct, *TEXT)
async def add_q_correct(message: Message, state: FSMContext):
    if message.text.strip() not in {"1", "2", "3", "4"}:
        await message.answer("Нужна цифра от 1 до 4.")
        return
    data = await state.get_data()
    db.add_question(data["category_id"], data["text"], data["answers"], int(message.text) - 1)
    await state.clear()
    await message.answer("Вопрос добавлен.", reply_markup=kb.admin_menu())

# Изменить вопрос
@router.callback_query(F.data.startswith("admq:edit_q:"))
async def edit_q_chosen(call: CallbackQuery, state: FSMContext):
    qid = int(call.data.split(":")[2])
    await show(call, question_card(qid) + "\n\nЧто изменить?", kb.admin_question_menu(qid))

@router.callback_query(F.data.startswith("admqe:"))
async def edit_q_part(call: CallbackQuery, state: FSMContext):
    _, part, qid = call.data.split(":")
    qid = int(qid)
    if part == "text":
        await state.set_data({"question_id": qid})
        await state.set_state(EditQuestion.text)
        await show(call, f"Текущий текст:\n{db.get_question(qid)['text']}\n\nВведите новый текст вопроса:",
                   kb.admin_back())
    elif part == "ans":
        await show(call, "Какой вариант ответа изменить?", kb.admin_answers(db.get_answers(qid), "edit"))
    else:
        await show(call, "Какой вариант сделать правильным?", kb.admin_answers(db.get_answers(qid), "right"))

@router.message(EditQuestion.text, *TEXT)
async def edit_q_text(message: Message, state: FSMContext):
    data = await state.get_data()
    db.update_question_text(data["question_id"], message.text)
    await state.clear()
    await message.answer("Текст вопроса изменён.", reply_markup=kb.admin_menu())

@router.callback_query(F.data.startswith("admans:"))
async def answer_chosen(call: CallbackQuery, state: FSMContext):
    _, mode, aid = call.data.split(":")
    answer = db.get_answer(int(aid))
    if answer is None:
        await show(call, "Такого варианта уже нет.", kb.admin_menu())
        return
    if mode == "edit":
        await state.set_data({"answer_id": answer["id"]})
        await state.set_state(EditAnswer.text)
        await show(call, f"Текущий вариант: {answer['text']}\n\nВведите новый текст варианта:", kb.admin_back())
    else:
        db.set_correct_answer(answer["question_id"], answer["id"])
        await show(call, "Правильный ответ изменён.\n\n" + question_card(answer["question_id"]), kb.admin_menu())

@router.message(EditAnswer.text, *TEXT)
async def edit_answer_text(message: Message, state: FSMContext):
    data = await state.get_data()
    db.update_answer_text(data["answer_id"], message.text)
    await state.clear()
    await message.answer("Вариант ответа изменён.", reply_markup=kb.admin_menu())

# Удалить вопрос
@router.callback_query(F.data.startswith("admq:del_q:"))
async def del_q_chosen(call: CallbackQuery, state: FSMContext):
    qid = int(call.data.split(":")[2])
    await show(call, f"Удалить вопрос?\n\n{db.get_question(qid)['text']}", kb.confirm_delete(f"admdel:{qid}"))

@router.callback_query(F.data.startswith("admdel:"))
async def del_q_confirm(call: CallbackQuery, state: FSMContext):
    db.delete_question(int(call.data.split(":")[1]))
    await show(call, "Вопрос удалён.", kb.admin_menu())