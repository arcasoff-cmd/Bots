from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
from database import DB
from utils import rkb

router = Router()

MAIN_MENU = rkb(["🤖 Мои боты", "➕ Создать бота", "📊 Статистика", "📋 Шаблоны", "❓ Помощь"])

@router.message(Command("start"))
async def start(msg: Message):
    await DB.execute("INSERT OR IGNORE INTO users(id,username) VALUES(?,?)",
                     (msg.from_user.id, msg.from_user.username))
    await msg.answer("👋 Добро пожаловать в Конструктор ботов!\n\n"
                     "Здесь вы можете создавать своих Telegram ботов без программирования.",
                     reply_markup=MAIN_MENU)

@router.message(F.text == "❓ Помощь")
async def help_cmd(msg: Message):
    await msg.answer(
        "📖 <b>Инструкция:</b>\n\n"
        "1️⃣ Создайте бота через @BotFather\n"
        "2️⃣ Скопируйте токен\n"
        "3️⃣ Нажмите «➕ Создать бота»\n"
        "4️⃣ Настройте команды, кнопки, автоответы\n\n"
        "📋 <b>Шаблоны</b> - готовые боты\n"
        "📊 <b>Статистика</b> - аналитика", parse_mode="HTML")