import random
import sqlite3
from contextlib import contextmanager

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id   INTEGER NOT NULL UNIQUE,
    username      TEXT,
    first_name    TEXT,
    registered_at TEXT NOT NULL DEFAULT (datetime('now')),
    is_admin      INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS categories (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS questions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL REFERENCES categories(id),
    text        TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS answers (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    text        TEXT NOT NULL,
    is_correct  INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS results (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id   INTEGER NOT NULL REFERENCES users(id),
    score     INTEGER NOT NULL,
    total     INTEGER NOT NULL,
    played_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

# Открывает соединение, сохраняет изменения и закрывает его
@contextmanager
def connect(path=None):
    conn = sqlite3.connect(path or config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def init_db():
    with connect() as c:
        c.executescript(SCHEMA)

# Пользователи
def upsert_user(telegram_id, username, first_name, is_admin=None):
    flag = None if is_admin is None else int(is_admin)
    with connect() as c:
        c.execute(
            """INSERT INTO users (telegram_id, username, first_name, is_admin)
               VALUES (?, ?, ?, COALESCE(?, 0))
               ON CONFLICT(telegram_id) DO UPDATE SET
                 username = excluded.username,
                 first_name = excluded.first_name,
                 is_admin = COALESCE(?, users.is_admin)""",
            (telegram_id, username, first_name, flag, flag),
        )
        return c.execute("SELECT id FROM users WHERE telegram_id = ?", (telegram_id,)).fetchone()["id"]

# Роли в базе ADMIN_IDS
def sync_admins(admin_ids):
    ids = list(admin_ids)
    with connect() as c:
        if ids:
            marks = ",".join("?" * len(ids))
            c.execute(f"UPDATE users SET is_admin = CASE WHEN telegram_id IN ({marks}) THEN 1 ELSE 0 END", ids)
        else:
            c.execute("UPDATE users SET is_admin = 0")

def get_user(telegram_id):
    with connect() as c:
        return c.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)).fetchone()

def is_admin(telegram_id):
    u = get_user(telegram_id)
    return bool(u and u["is_admin"])

# Категории
def get_categories(only_with_questions=False):
    sql = """SELECT c.id, c.name, COUNT(q.id) AS q_count
             FROM categories c LEFT JOIN questions q ON q.category_id = c.id
             GROUP BY c.id"""
    if only_with_questions:
        sql += " HAVING COUNT(q.id) > 0"
    with connect() as c:
        return c.execute(sql + " ORDER BY c.name").fetchall()

def get_category(category_id):
    with connect() as c:
        return c.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()

def add_category(name):
    try:
        with connect() as c:
            return c.execute("INSERT INTO categories (name) VALUES (?)", (name.strip(),)).lastrowid
    except sqlite3.IntegrityError:
        return None

def rename_category(category_id, name):
    try:
        with connect() as c:
            c.execute("UPDATE categories SET name = ? WHERE id = ?", (name.strip(), category_id))
        return True
    except sqlite3.IntegrityError:
        return False

def delete_category(category_id):
    with connect() as c:
        n = c.execute("SELECT COUNT(*) FROM questions WHERE category_id = ?", (category_id,)).fetchone()[0]
        if n:
            return False
        c.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        return True

# Вопросы и ответы
def add_question(category_id, text, answers, correct_index):
    with connect() as c:
        qid = c.execute(
            "INSERT INTO questions (category_id, text) VALUES (?, ?)", (category_id, text.strip())
        ).lastrowid
        for i, a in enumerate(answers):
            c.execute(
                "INSERT INTO answers (question_id, text, is_correct) VALUES (?, ?, ?)",
                (qid, a.strip(), int(i == correct_index)),
            )
        return qid

def get_questions(category_id):
    with connect() as c:
        return c.execute(
            "SELECT * FROM questions WHERE category_id = ? ORDER BY id", (category_id,)
        ).fetchall()

def get_question(question_id):
    with connect() as c:
        return c.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()

def get_answers(question_id):
    with connect() as c:
        return c.execute("SELECT * FROM answers WHERE question_id = ? ORDER BY id", (question_id,)).fetchall()

def get_answer(answer_id):
    with connect() as c:
        return c.execute("SELECT * FROM answers WHERE id = ?", (answer_id,)).fetchone()

def update_answer_text(answer_id, text):
    with connect() as c:
        c.execute("UPDATE answers SET text = ? WHERE id = ?", (text.strip(), answer_id))

def set_correct_answer(question_id, answer_id):
    with connect() as c:
        c.execute("UPDATE answers SET is_correct = (id = ?) WHERE question_id = ?", (answer_id, question_id))

def update_question_text(question_id, text):
    with connect() as c:
        c.execute("UPDATE questions SET text = ? WHERE id = ?", (text.strip(), question_id))

def delete_question(question_id):
    with connect() as c:
        c.execute("DELETE FROM questions WHERE id = ?", (question_id,))

def pick_random_questions(category_id, limit=None):
    limit = limit or config.QUESTIONS_PER_QUIZ
    ids = [q["id"] for q in get_questions(category_id)]
    random.shuffle(ids)
    return ids[:limit]

# Результаты и рейтинг
def save_result(user_id, score, total):
    with connect() as c:
        c.execute("INSERT INTO results (user_id, score, total) VALUES (?, ?, ?)", (user_id, score, total))

# Таблица лидеров
def get_leaderboard(limit=None):
    with connect() as c:
        return c.execute(
            """SELECT u.first_name, u.username, SUM(r.score) AS total_score
               FROM results r JOIN users u ON u.id = r.user_id
               GROUP BY u.id
               ORDER BY total_score DESC, u.id
               LIMIT ?""",
            (limit or config.LEADERBOARD_SIZE,),
        ).fetchall()

def get_user_place(telegram_id):
    with connect() as c:
        rows = c.execute(
            """SELECT u.telegram_id, SUM(r.score) AS s
               FROM results r JOIN users u ON u.id = r.user_id
               GROUP BY u.id ORDER BY s DESC, u.id"""
        ).fetchall()
    for place, row in enumerate(rows, start=1):
        if row["telegram_id"] == telegram_id:
            return place, row["s"]
    return None