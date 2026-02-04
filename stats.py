from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from database import DB
from utils import ikb
from datetime import datetime, timedelta

router = Router()


@router.callback_query(F.data.startswith("stats:"))
async def stats_menu(cb: CallbackQuery):
    bot_id = int(cb.data.split(":")[1])

    total = await DB.fetchone("SELECT COUNT(*) as c FROM bot_users WHERE bot_id=?", (bot_id,))
    today = datetime.now().strftime("%Y-%m-%d")
    week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")

    today_users = await DB.fetchone(
        "SELECT COUNT(*) as c FROM bot_users WHERE bot_id=? AND date(joined_at)=?",
        (bot_id, today))

    week_users = await DB.fetchone(
        "SELECT COUNT(*) as c FROM bot_users WHERE bot_id=? AND date(joined_at)>=?",
        (bot_id, week_ago))

    msgs = await DB.fetchone(
        "SELECT SUM(count) as c FROM stats WHERE bot_id=? AND event='message'",
        (bot_id,))

    clicks = await DB.fetchone("SELECT SUM(clicks) as c FROM bot_users WHERE bot_id=?", (bot_id,))

    refs = await DB.fetchone(
        "SELECT COUNT(*) as c FROM bot_users WHERE bot_id=? AND ref_by IS NOT NULL",
        (bot_id,))

    text = (
        f"📊 <b>Статистика бота</b>\n\n"
        f"👥 Всего пользователей: {total['c']}\n"
        f"📅 Сегодня: +{today_users['c'] or 0}\n"
        f"📆 За неделю: +{week_users['c'] or 0}\n\n"
        f"💬 Сообщений: {msgs['c'] or 0}\n"
        f"👆 Кликов: {clicks['c'] or 0}\n"
        f"🔗 По рефералам: {refs['c'] or 0}"
    )

    btns = [
        {"text": "📋 Логи", "cb": f"logs:{bot_id}"},
        {"text": "📈 По дням", "cb": f"daily:{bot_id}"},
        {"text": "◀️ Назад", "cb": f"bot:{bot_id}"}
    ]
    await cb.message.edit_text(text, reply_markup=ikb(btns), parse_mode="HTML")


@router.callback_query(F.data.startswith("logs:"))
async def logs_menu(cb: CallbackQuery):
    bot_id = int(cb.data.split(":")[1])
    logs = await DB.fetchall(
        "SELECT * FROM logs WHERE bot_id=? ORDER BY created_at DESC LIMIT 20",
        (bot_id,))

    text = "📋 <b>Последние действия:</b>\n\n"
    if logs:
        for l in logs:
            text += f"• {l['action']}: {l['data'][:30] if l['data'] else ''}\n"
    else:
        text += "Нет логов"

    btns = [{"text": "◀️ Назад", "cb": f"stats:{bot_id}"}]
    await cb.message.edit_text(text, reply_markup=ikb(btns), parse_mode="HTML")


@router.callback_query(F.data.startswith("daily:"))
async def daily_stats(cb: CallbackQuery):
    bot_id = int(cb.data.split(":")[1])

    text = "📈 <b>Статистика по дням:</b>\n\n"
    for i in range(7):
        date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        cnt = await DB.fetchone(
            "SELECT COUNT(*) as c FROM bot_users WHERE bot_id=? AND date(joined_at)=?",
            (bot_id, date))
        text += f"{date}: +{cnt['c']}\n"

    btns = [{"text": "◀️ Назад", "cb": f"stats:{bot_id}"}]
    await cb.message.edit_text(text, reply_markup=ikb(btns), parse_mode="HTML")


@router.message(F.text == "📊 Статистика")
async def global_stats(msg: Message):
    bots = await DB.fetchall("SELECT * FROM bots WHERE owner_id=?", (msg.from_user.id,))

    total_users = 0
    for b in bots:
        cnt = await DB.fetchone("SELECT COUNT(*) as c FROM bot_users WHERE bot_id=?", (b['id'],))
        total_users += cnt['c']

    text = (
        f"📊 <b>Общая статистика</b>\n\n"
        f"🤖 Ботов: {len(bots)}\n"
        f"👥 Пользователей: {total_users}"
    )
    await msg.answer(text, parse_mode="HTML")