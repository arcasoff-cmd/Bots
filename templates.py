from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import DB
from utils import ikb

router = Router()

TEMPLATES = {
    "referral": {
        "name": "🔗 Реферальный бот",
        "desc": "Бот с реферальной системой",
        "welcome": "Привет! Приглашай друзей и получай бонусы!\n\nТвоя реф. ссылка: {ref_link}",
        "commands": [("start", "Приветствие"), ("balance", "Баланс: {balance} баллов\nРефералов: {refs}"),
                     ("top", "🏆 Топ рефоводов")],
        "buttons": [("reply", "💰 Баланс", "balance"), ("reply", "👥 Рефералы", "refs"),
                    ("reply", "🔗 Моя ссылка", "link")]
    },
    "clicker": {
        "name": "👆 Кликер бот",
        "desc": "Игра-кликер",
        "welcome": "👆 Жми на кнопку и зарабатывай монеты!",
        "commands": [("start", "Приветствие"), ("balance", "💰 Монеты: {coins}")],
        "buttons": [("inline", "👆 Клик!", "click"), ("inline", "🏆 Топ", "top")]
    },
    "support": {
        "name": "🎧 Бот поддержки",
        "desc": "Бот обратной связи",
        "welcome": "Здравствуйте! Напишите ваш вопрос.",
        "commands": [("start", "Приветствие")],
        "buttons": [("reply", "📝 Написать", "write"), ("reply", "❓ FAQ", "faq")]
    },
    "quiz": {
        "name": "❓ Квиз бот",
        "desc": "Бот с викторинами",
        "welcome": "Привет! Готов к викторине?",
        "commands": [("start", "Приветствие"), ("play", "Начать игру")],
        "buttons": [("inline", "🎮 Играть", "play"), ("inline", "🏆 Рейтинг", "rating")]
    }
}


class TplStates(StatesGroup):
    token = State()


@router.message(F.text == "📋 Шаблоны")
async def templates_menu(msg: Message):
    btns = [{"text": t['name'], "cb": f"tpl:{k}"} for k, t in TEMPLATES.items()]
    await msg.answer("📋 <b>Шаблоны ботов:</b>\n\nВыберите готовый шаблон:",
                     reply_markup=ikb(btns, 1), parse_mode="HTML")


@router.callback_query(F.data.startswith("tpl:"))
async def tpl_info(cb: CallbackQuery):
    tpl_id = cb.data.split(":")[1]
    tpl = TEMPLATES.get(tpl_id)
    if not tpl:
        return await cb.answer("Шаблон не найден")

    text = (
        f"{tpl['name']}\n\n"
        f"📝 {tpl['desc']}\n\n"
        f"⚡ Команды: {len(tpl['commands'])}\n"
        f"🔘 Кнопки: {len(tpl['buttons'])}"
    )
    btns = [
        {"text": "✅ Использовать", "cb": f"use_tpl:{tpl_id}"},
        {"text": "◀️ Назад", "cb": "back_tpl"}
    ]
    await cb.message.edit_text(text, reply_markup=ikb(btns))


@router.callback_query(F.data.startswith("use_tpl:"))
async def use_tpl(cb: CallbackQuery, state: FSMContext):
    tpl_id = cb.data.split(":")[1]
    await state.update_data(tpl_id=tpl_id)
    await state.set_state(TplStates.token)
    await cb.message.edit_text("📝 Отправьте токен бота от @BotFather:")


@router.message(TplStates.token)
async def apply_tpl(msg: Message, state: FSMContext):
    from aiogram import Bot

    data = await state.get_data()
    tpl = TEMPLATES.get(data['tpl_id'])
    token = msg.text.strip()

    try:
        test_bot = Bot(token=token)
        info = await test_bot.get_me()
        await test_bot.session.close()

        bot_id = await DB.insert(
            "INSERT INTO bots(owner_id,token,name,username,welcome_msg) VALUES(?,?,?,?,?)",
            (msg.from_user.id, token, info.first_name, info.username, tpl['welcome']))

        for cmd, resp in tpl['commands']:
            await DB.execute("INSERT INTO commands(bot_id,cmd,response) VALUES(?,?,?)",
                             (bot_id, cmd, resp))

        for btn_type, name, content in tpl['buttons']:
            await DB.execute("INSERT INTO buttons(bot_id,name,btn_type,content) VALUES(?,?,?,?)",
                             (bot_id, name, btn_type, content))

        await state.clear()
        await msg.answer(f"✅ Бот @{info.username} создан по шаблону «{tpl['name']}»!")
    except Exception as e:
        await msg.answer(f"❌ Ошибка: {e}")


@router.callback_query(F.data == "back_tpl")
async def back_tpl(cb: CallbackQuery):
    await templates_menu(cb.message)