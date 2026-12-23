import os

from dotenv import load_dotenv

load_dotenv()

# Токен бота
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# Telegram id администраторов
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",") if x}

# Файл БД
DB_PATH = os.getenv("DB_PATH", "quiz.db")

# Кол-во вопросов в одной викторине
QUESTIONS_PER_QUIZ = 10

# Кол-во игроков в таблице лидеров
LEADERBOARD_SIZE = 5