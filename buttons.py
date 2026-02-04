from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import DB
from utils import ikb

router = Router()


class BtnStates(StatesGroup):
    add_name = State()
    add_type = State()
    add_content = State()
    add_url = State()


@router.callback_query(F.data.startswith("btns:"))
async def btns_menu(cb: CallbackQuery):
    bot_id = int(cb.data.split(":")[1])
    btns = await DB.fetchall("SELECT * FROM buttons WHERE bot_id=?", (bot_id,))

    text = "🔘 <b>Кнопки бота:</b>\n\n"
    if btns:
        for b in btns:
            icon = "🔗" if b['btn_type'] == 'url' else "📌" if b['btn_type'] == 'inline' else "📝"
            text += f"{icon} {b['name']} ({b['btn_type']})\n"
    else:
        text += "Нет кнопок"

    menu_btns = [
        {"text": "📝 Reply кнопка", "cb": f"add_btn:reply:{bot_id}"},
        {"text": "📌 Inline кнопка", "cb": f"add_btn:inline:{bot_id}"},
        {"text": "🔗 URL кнопка", "cb": f"add_btn:url:{bot_id}"},
        {"text": "🗑 Удалить", "cb": f"del_btn:{bot_id}"},
        {"text": "◀️ Назад", "cb": f"bot:{bot_id}"}
    ]
    await cb.message.edit_text(text, reply_markup=ikb(menu_btns, 2), parse_mode="HTML")


@router.callback_query(F.data.startswith("add_btn:"))
async def add_btn(cb: CallbackQuery, state: FSMContext):
    _, btn_type, bot_id = cb.data.split(":")
    await state.update_data(bot_id=int(bot_id), btn_type=btn_type)
    await state.set_state(BtnStates.add_name)
    await cb.message.edit_text("📝 Введите текст кнопки:")


@router.message(BtnStates.add_name)
async def save_btn_name(msg: Message, state: FSMContext):
    data = await state.get_data()
    await state.update_data(name=msg.text)

    if data['btn_type'] == 'url':
        await state.set_state(BtnStates.add_url)
        await msg.answer("🔗 Введите URL:")
    else:
        await state.set_state(BtnStates.add_content)
        await msg.answer("📝 Введите текст ответа при нажатии (можно с медиа):")


@router.message(BtnStates.add_url)
async def save_url(msg: Message, state: FSMContext):
    data = await state.get_data()
    await DB.execute("INSERT INTO buttons(bot_id,name,btn_type,url) VALUES(?,?,?,?)",
                     (data['bot_id'], data['name'], 'url', msg.text))
    await state.clear()
    await msg.answer("✅ URL кнопка добавлена!")


@router.message(BtnStates.add_content)
async def save_btn_content(msg: Message, state: FSMContext):
    data = await state.get_data()
    text = msg.text or msg.caption or ""

    media = ""
    if msg.photo:
        media = f"photo:{msg.photo[-1].file_id}"
    elif msg.video:
        media = f"video:{msg.video.file_id}"

    content = f"{text}|{media}" if media else text

    await DB.execute("INSERT INTO buttons(bot_id,name,btn_type,content) VALUES(?,?,?,?)",
                     (data['bot_id'], data['name'], data['btn_type'], content))
    await state.clear()
    await msg.answer("✅ Кнопка добавлена!")


@router.callback_query(F.data.startswith("del_btn:"))
async def del_btn_menu(cb: CallbackQuery):
    bot_id = int(cb.data.split(":")[1])
    btns = await DB.fetchall("SELECT * FROM buttons WHERE bot_id=?", (bot_id,))

    if not btns:
        return await cb.answer("Нет кнопок")

    menu = [{"text": b['name'], "cb": f"rm_btn:{b['id']}:{bot_id}"} for b in btns]
    menu.append({"text": "◀️ Назад", "cb": f"btns:{bot_id}"})
    await cb.message.edit_text("🗑 Выберите кнопку для удаления:", reply_markup=ikb(menu, 1))


@router.callback_query(F.data.startswith("rm_btn:"))
async def rm_btn(cb: CallbackQuery):
    _, btn_id, bot_id = cb.data.split(":")
    await DB.execute("DELETE FROM buttons WHERE id=?", (btn_id,))
    await cb.answer("Удалено!")
    await btns_menu(cb)