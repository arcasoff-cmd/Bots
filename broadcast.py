from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import DB
from utils import ikb

router = Router()


class BCStates(StatesGroup):
    message = State()


@router.callback_query(F.data.startswith("bc:"))
async def bc_menu(cb: CallbackQuery, state: FSMContext):
    bot_id = int(cb.data.split(":")[1])
    users = await DB.fetchone("SELECT COUNT(*) as c FROM bot_users WHERE bot_id=?", (bot_id,))

    await state.update_data(bot_id=bot_id)
    await state.set_state(BCStates.message)

    await cb.message.edit_text(
        f"📢 <b>Рассылка</b>\n\n"
        f"👥 Получателей: {users['c']}\n\n"
        f"Отправьте сообщение для рассылки (текст/фото/видео):",
        parse_mode="HTML")


@router.message(BCStates.message)
async def do_broadcast(msg: Message, state: FSMContext):
    data = await state.get_data()
    bot_id = data['bot_id']

    bot_data = await DB.fetchone("SELECT token FROM bots WHERE id=?", (bot_id,))
    users = await DB.fetchall("SELECT user_id FROM bot_users WHERE bot_id=?", (bot_id,))

    if not users:
        await state.clear()
        return await msg.answer("❌ Нет пользователей")

    await msg.answer(f"📤 Рассылка началась на {len(users)} пользователей...")

    child_bot = Bot(token=bot_data['token'])
    success, fail = 0, 0

    for u in users:
        try:
            if msg.photo:
                await child_bot.send_photo(u['user_id'], msg.photo[-1].file_id, caption=msg.caption)
            elif msg.video:
                await child_bot.send_video(u['user_id'], msg.video.file_id, caption=msg.caption)
            elif msg.document:
                await child_bot.send_document(u['user_id'], msg.document.file_id, caption=msg.caption)
            else:
                await child_bot.send_message(u['user_id'], msg.text)
            success += 1
        except:
            fail += 1

    await child_bot.session.close()
    await state.clear()
    await msg.answer(f"✅ Рассылка завершена!\n\n✓ Доставлено: {success}\n✗ Ошибок: {fail}")