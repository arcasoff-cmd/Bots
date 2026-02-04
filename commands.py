from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import DB
from utils import ikb

router = Router()


class CmdStates(StatesGroup):
    add_cmd = State()
    add_response = State()
    add_trigger = State()
    add_auto_response = State()


@router.callback_query(F.data.startswith("cmds:"))
async def cmds_menu(cb: CallbackQuery):
    bot_id = int(cb.data.split(":")[1])
    cmds = await DB.fetchall("SELECT * FROM commands WHERE bot_id=?", (bot_id,))

    text = "⚡ <b>Команды бота:</b>\n\n"
    if cmds:
        text += "\n".join([f"/{c['cmd']} - {c['response'][:30]}..." for c in cmds])
    else:
        text += "Нет команд"

    btns = [
        {"text": "➕ Добавить", "cb": f"add_cmd:{bot_id}"},
        {"text": "🗑 Удалить", "cb": f"del_cmd:{bot_id}"},
        {"text": "◀️ Назад", "cb": f"bot:{bot_id}"}
    ]
    await cb.message.edit_text(text, reply_markup=ikb(btns), parse_mode="HTML")


@router.callback_query(F.data.startswith("add_cmd:"))
async def add_cmd(cb: CallbackQuery, state: FSMContext):
    bot_id = int(cb.data.split(":")[1])
    await state.update_data(bot_id=bot_id)
    await state.set_state(CmdStates.add_cmd)
    await cb.message.edit_text("📝 Введите команду (без /):")


@router.message(CmdStates.add_cmd)
async def save_cmd_name(msg: Message, state: FSMContext):
    await state.update_data(cmd=msg.text.strip().replace("/", ""))
    await state.set_state(CmdStates.add_response)
    await msg.answer("📝 Введите ответ на команду (можно прикрепить медиа):")


@router.message(CmdStates.add_response)
async def save_cmd(msg: Message, state: FSMContext):
    data = await state.get_data()
    media_type, media_id = None, None
    text = msg.text or msg.caption or ""

    if msg.photo:
        media_type, media_id = "photo", msg.photo[-1].file_id
    elif msg.video:
        media_type, media_id = "video", msg.video.file_id
    elif msg.document:
        media_type, media_id = "document", msg.document.file_id

    await DB.execute("INSERT INTO commands(bot_id,cmd,response,media_type,media_id) VALUES(?,?,?,?,?)",
                     (data['bot_id'], data['cmd'], text, media_type, media_id))
    await state.clear()
    await msg.answer(f"✅ Команда /{data['cmd']} добавлена!")


@router.callback_query(F.data.startswith("auto:"))
async def auto_menu(cb: CallbackQuery):
    bot_id = int(cb.data.split(":")[1])
    autos = await DB.fetchall("SELECT * FROM autoreply WHERE bot_id=?", (bot_id,))

    text = "💬 <b>Автоответы:</b>\n\n"
    if autos:
        text += "\n".join([f"«{a['trigger']}» → {a['response'][:30]}..." for a in autos])
    else:
        text += "Нет автоответов"

    btns = [
        {"text": "➕ Добавить", "cb": f"add_auto:{bot_id}"},
        {"text": "🗑 Удалить", "cb": f"del_auto:{bot_id}"},
        {"text": "◀️ Назад", "cb": f"bot:{bot_id}"}
    ]
    await cb.message.edit_text(text, reply_markup=ikb(btns), parse_mode="HTML")


@router.callback_query(F.data.startswith("add_auto:"))
async def add_auto(cb: CallbackQuery, state: FSMContext):
    bot_id = int(cb.data.split(":")[1])
    await state.update_data(bot_id=bot_id)
    await state.set_state(CmdStates.add_trigger)
    await cb.message.edit_text("📝 Введите триггер-слово:")


@router.message(CmdStates.add_trigger)
async def save_trigger(msg: Message, state: FSMContext):
    await state.update_data(trigger=msg.text.strip().lower())
    await state.set_state(CmdStates.add_auto_response)
    await msg.answer("📝 Введите ответ:")


@router.message(CmdStates.add_auto_response)
async def save_auto(msg: Message, state: FSMContext):
    data = await state.get_data()
    media_type, media_id = None, None
    text = msg.text or msg.caption or ""

    if msg.photo:
        media_type, media_id = "photo", msg.photo[-1].file_id
    elif msg.video:
        media_type, media_id = "video", msg.video.file_id

    await DB.execute("INSERT INTO autoreply(bot_id,trigger,response,media_type,media_id) VALUES(?,?,?,?,?)",
                     (data['bot_id'], data['trigger'], text, media_type, media_id))
    await state.clear()
    await msg.answer(f"✅ Автоответ на «{data['trigger']}» добавлен!")