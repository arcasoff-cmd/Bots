from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from database import DB
from datetime import datetime

def ikb(buttons, row_width=2):
    kb = []
    row = []
    for b in buttons:
        if isinstance(b, dict):
            if 'url' in b:
                row.append(InlineKeyboardButton(text=b['text'], url=b['url']))
            else:
                row.append(InlineKeyboardButton(text=b['text'], callback_data=b.get('cb', b['text'])))
        if len(row) >= row_width:
            kb.append(row)
            row = []
    if row: kb.append(row)
    return InlineKeyboardMarkup(inline_keyboard=kb)

def rkb(buttons, row_width=2):
    kb = []
    row = []
    for b in buttons:
        row.append(KeyboardButton(text=b))
        if len(row) >= row_width:
            kb.append(row)
            row = []
    if row: kb.append(row)
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

async def log_action(bot_id, user_id, action, data=""):
    await DB.execute("INSERT INTO logs(bot_id,user_id,action,data) VALUES(?,?,?,?)",
                     (bot_id, user_id, action, data))

async def add_stat(bot_id, event):
    date = datetime.now().strftime("%Y-%m-%d")
    row = await DB.fetchone("SELECT id,count FROM stats WHERE bot_id=? AND event=? AND date=?",
                            (bot_id, event, date))
    if row:
        await DB.execute("UPDATE stats SET count=count+1 WHERE id=?", (row['id'],))
    else:
        await DB.execute("INSERT INTO stats(bot_id,event,date) VALUES(?,?,?)", (bot_id, event, date))

async def notify_owner(bot, owner_id, text):
    try:
        await bot.send_message(owner_id, f"🔔 {text}")
    except: pass