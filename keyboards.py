from aiogram.types import InlineKeyboardButton as Btn
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

def _kb(rows):
    return InlineKeyboardMarkup(inline_keyboard=rows)

def main_menu(is_admin=False):
    rows = [
        [Btn(text="Начать викторину", callback_data="menu:quiz"), Btn(text="Категории", callback_data="menu:cats")],
        [Btn(text="Рейтинг", callback_data="menu:rating"), Btn(text="Помощь", callback_data="menu:help")],
    ]
    if is_admin:
        rows.append([Btn(text="Панель администратора", callback_data="menu:admin")])
    return _kb(rows)

def back_to_menu():
    return _kb([[Btn(text="В главное меню", callback_data="menu:main")]])

# Экран категории
def categories_info():
    return _kb([
        [Btn(text="Начать викторину", callback_data="menu:quiz")],
        [Btn(text="В главное меню", callback_data="menu:main")],
    ])

def categories_kb(categories):
    b = InlineKeyboardBuilder()
    for c in categories:
        b.row(Btn(text=f"{c['name']} ({c['q_count']})", callback_data=f"cat:{c['id']}"))
    b.row(Btn(text="Назад в меню", callback_data="menu:main"))
    return b.as_markup()

def answers_kb(answers):
    b = InlineKeyboardBuilder()
    for a in answers:
        b.row(Btn(text=a["text"], callback_data=f"ans:{a['id']}"))
    return b.as_markup()

def after_quiz():
    return _kb([
        [Btn(text="Играть ещё", callback_data="menu:quiz"), Btn(text="Рейтинг", callback_data="menu:rating")],
        [Btn(text="В главное меню", callback_data="menu:main")],
    ])

# Экран администратора
def admin_menu():
    return _kb([
        [Btn(text="Добавить категорию", callback_data="adm:add_cat")],
        [Btn(text="Изменить категорию", callback_data="adm:ren_cat"), Btn(text="Удалить категорию", callback_data="adm:del_cat")],
        [Btn(text="Добавить вопрос", callback_data="adm:add_q")],
        [Btn(text="Изменить вопрос", callback_data="adm:edit_q"), Btn(text="Удалить вопрос", callback_data="adm:del_q")],
        [Btn(text="Назад", callback_data="menu:main")],
    ])

def admin_back():
    return _kb([[Btn(text="Назад в панель", callback_data="menu:admin")]])

def admin_categories(categories, mode):
    b = InlineKeyboardBuilder()
    for c in categories:
        b.row(Btn(text=f"{c['name']} ({c['q_count']})", callback_data=f"admcat:{mode}:{c['id']}"))
    b.row(Btn(text="Назад в панель", callback_data="menu:admin"))
    return b.as_markup()

def admin_questions(questions, mode):
    b = InlineKeyboardBuilder()
    for q in questions:
        title = q["text"] if len(q["text"]) <= 40 else q["text"][:37] + "..."
        b.row(Btn(text=title, callback_data=f"admq:{mode}:{q['id']}"))
    b.row(Btn(text="Назад в панель", callback_data="menu:admin"))
    return b.as_markup()

def confirm_delete(yes_data):
    return _kb([[
        Btn(text="Да, удалить", callback_data=yes_data),
        Btn(text="Отмена", callback_data="menu:admin"),
    ]])

def admin_question_menu(question_id):
    return _kb([
        [Btn(text="Изменить текст вопроса", callback_data=f"admqe:text:{question_id}")],
        [Btn(text="Изменить вариант ответа", callback_data=f"admqe:ans:{question_id}")],
        [Btn(text="Изменить правильный ответ", callback_data=f"admqe:right:{question_id}")],
        [Btn(text="Назад в панель", callback_data="menu:admin")],
    ])

def admin_answers(answers, mode):
    b = InlineKeyboardBuilder()
    for a in answers:
        mark = "✅ " if a["is_correct"] else ""
        b.row(Btn(text=mark + a["text"], callback_data=f"admans:{mode}:{a['id']}"))
    b.row(Btn(text="Назад в панель", callback_data="menu:admin"))
    return b.as_markup()