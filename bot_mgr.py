from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import DB
from utils import ikb, rkb

router = Router()


class BotStates(StatesGroup):
    add_token = State()
    edit_welcome = State()


@router.message(F.text == "➕ Создать бота")
async def add_bot(msg: Message, state: FSMContext):
    await state.set_state(BotStates.add_token)
    await msg.answer("📝 Отправьте токен бота от @BotFather:")


@router.message(BotStates.add_token)
async def save_token(msg: Message, state: FSMContext):
    token = msg.text.strip()
    try:
        test_bot = Bot(token=token)
        info = await test_bot.get_me()
        await test_bot.session.close()

        await DB.execute(
            "INSERT INTO bots(owner_id,token,name,username,welcome_msg) VALUES(?,?,?,?,?)",
            (msg.from_user.id, token, info.first_name, info.username, "Добро пожаловать!"))

        await state.clear()
        await msg.answer(f"✅ Бот @{info.username} добавлен!\n\nИспользуйте «🤖 Мои боты» для настройки.")
    except Exception as e:
        await msg.answer(f"❌ Ошибка: {e}\nПроверьте токен.")


@router.message(F.text == "🤖 Мои боты")
async def my_bots(msg: Message):
    bots = await DB.fetchall("SELECT * FROM bots WHERE owner_id=?", (msg.from_user.id,))
    if not bots:
        return await msg.answer("У вас нет ботов. Нажмите «➕ Создать бота»")

    btns = [{"text": f"{'🟢' if b['status'] else '🔴'} {b['name']}", "cb": f"bot:{b['id']}"} for b in bots]
    await msg.answer("📋 Ваши боты:", reply_markup=ikb(btns, 1))


@router.callback_query(F.data.startswith("bot:"))
async def bot_menu(cb: CallbackQuery):
    bot_id = int(cb.data.split(":")[1])
    bot = await DB.fetchone("SELECT * FROM bots WHERE id=? AND owner_id=?", (bot_id, cb.from_user.id))
    if not bot:
        return await cb.answer("Бот не найден")

    users = await DB.fetchone("SELECT COUNT(*) as c FROM bot_users WHERE bot_id=?", (bot_id,))

    text = (f"🤖 <b>{bot['name']}</b>\n"
            f"👤 @{bot['username']}\n"
            f"📊 Пользователей: {users['c']}\n"
            f"📝 Приветствие: {bot['welcome_msg'][:50]}...")

    btns = [
        {"text": "📝 Приветствие", "cb": f"welcome:{bot_id}"},
        {"text": "⚡ Команды", "cb": f"cmds:{bot_id}"},
        {"text": "💬 Автоответы", "cb": f"auto:{bot_id}"},
        {"text": "🔘 Кнопки", "cb": f"btns:{bot_id}"},
        {"text": "📢 Рассылка", "cb": f"bc:{bot_id}"},
        {"text": "📊 Статистика", "cb": f"stats:{bot_id}"},
        {"text": "🔄 Вкл/Выкл", "cb": f"toggle:{bot_id}"},
        {"text": "🗑 Удалить", "cb": f"del:{bot_id}"},
        {"text": "◀️ Назад", "cb": "back_bots"}
    ]
    await cb.message.edit_text(text, reply_markup=ikb(btns, 2), parse_mode="HTML")


@router.callback_query(F.data.startswith("welcome:"))
async def edit_welcome(cb: CallbackQuery, state: FSMContext):
    bot_id = int(cb.data.split(":")[1])
    await state.update_data(bot_id=bot_id)
    await state.set_state(BotStates.edit_welcome)
    await cb.message.edit_text("📝 Отправьте новое приветственное сообщение:")


@router.message(BotStates.edit_welcome)
async def save_welcome(msg: Message, state: FSMContext):
    data = await state.get_data()
    await DB.execute("UPDATE bots SET welcome_msg=? WHERE id=?", (msg.text, data['bot_id']))
    await state.clear()
    await msg.answer("✅ Приветствие обновлено!")


@router.callback_query(F.data.startswith("toggle:"))
async def toggle_bot(cb: CallbackQuery):
    bot_id = int(cb.data.split(":")[1])
    await DB.execute("UPDATE bots SET status = NOT status WHERE id=?", (bot_id,))
    await cb.answer("Статус изменен!")
    await bot_menu(cb)


@router.callback_query(F.data.startswith("del:"))
async def del_bot(cb: CallbackQuery):
    bot_id = int(cb.data.split(":")[1])
    btns = [{"text": "✅ Да", "cb": f"confirm_del:{bot_id}"}, {"text": "❌ Нет", "cb": f"bot:{bot_id}"}]
    await cb.message.edit_text("⚠️ Удалить бота?", reply_markup=ikb(btns))


@router.callback_query(F.data.startswith("confirm_del:"))
async def confirm_del(cb: CallbackQuery):
    bot_id = int(cb.data.split(":")[1])
    await DB.execute("DELETE FROM bots WHERE id=?", (bot_id,))
    await DB.execute("DELETE FROM commands WHERE bot_id=?", (bot_id,))
    await DB.execute("DELETE FROM autoreply WHERE bot_id=?", (bot_id,))
    await DB.execute("DELETE FROM buttons WHERE bot_id=?", (bot_id,))
    await cb.answer("Бот удален!")
    await cb.message.edit_text("✅ Бот удален")


@router.callback_query(F.data == "back_bots")
async def back_bots(cb: CallbackQuery):
    await my_bots(cb.message)