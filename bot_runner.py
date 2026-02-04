import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery
from database import DB
from utils import ikb, rkb, log_action, add_stat, notify_owner


class ChildBot:
    def __init__(self, bot_data):
        self.data = bot_data
        self.bot = Bot(token=bot_data['token'])
        self.dp = Dispatcher()
        self.setup_handlers()

    def setup_handlers(self):
        @self.dp.message(F.text == "/start")
        async def start(msg: Message):
            ref_by = None
            if len(msg.text.split()) > 1:
                try:
                    ref_by = int(msg.text.split()[1])
                except:
                    pass

            await DB.execute(
                "INSERT OR IGNORE INTO bot_users(bot_id,user_id,username,ref_by) VALUES(?,?,?,?)",
                (self.data['id'], msg.from_user.id, msg.from_user.username, ref_by))

            await log_action(self.data['id'], msg.from_user.id, "start", "")
            await add_stat(self.data['id'], "start")

            welcome = self.data['welcome_msg']
            welcome = welcome.replace("{user}", msg.from_user.first_name)
            welcome = welcome.replace("{ref_link}", f"https://t.me/{self.data['username']}?start={msg.from_user.id}")

            btns = await DB.fetchall("SELECT * FROM buttons WHERE bot_id=?", (self.data['id'],))
            reply_btns = [b['name'] for b in btns if b['btn_type'] == 'reply']
            inline_btns = [{"text": b['name'], "cb": f"btn:{b['id']}"} for b in btns if b['btn_type'] == 'inline']
            inline_btns += [{"text": b['name'], "url": b['url']} for b in btns if b['btn_type'] == 'url']

            kb = rkb(reply_btns, 2) if reply_btns else None
            ikb_kb = ikb(inline_btns, 2) if inline_btns else None

            await msg.answer(welcome, reply_markup=kb or ikb_kb)
            await notify_owner(self.bot, self.data['owner_id'], f"Новый пользователь: @{msg.from_user.username}")

        @self.dp.message()
        async def handle_msg(msg: Message):
            await add_stat(self.data['id'], "message")
            await log_action(self.data['id'], msg.from_user.id, "message", msg.text or "")

            # Проверка команд
            if msg.text and msg.text.startswith("/"):
                cmd = msg.text[1:].split()[0]
                cmd_data = await DB.fetchone(
                    "SELECT * FROM commands WHERE bot_id=? AND cmd=?",
                    (self.data['id'], cmd))

                if cmd_data:
                    await self.send_response(msg, cmd_data)
                    return

            # Проверка кнопок
            btns = await DB.fetchall(
                "SELECT * FROM buttons WHERE bot_id=? AND btn_type='reply'",
                (self.data['id'],))

            for b in btns:
                if msg.text == b['name']:
                    await self.handle_button_click(msg, b)
                    return

            # Автоответы
            autos = await DB.fetchall("SELECT * FROM autoreply WHERE bot_id=?", (self.data['id'],))
            for a in autos:
                if a['trigger'].lower() in (msg.text or "").lower():
                    await self.send_response(msg, a)
                    return

        @self.dp.callback_query(F.data.startswith("btn:"))
        async def handle_btn(cb: CallbackQuery):
            btn_id = int(cb.data.split(":")[1])
            btn = await DB.fetchone("SELECT * FROM buttons WHERE id=?", (btn_id,))
            if btn:
                await self.handle_button_click(cb.message, btn, cb)

        @self.dp.callback_query(F.data == "click")
        async def handle_click(cb: CallbackQuery):
            await DB.execute(
                "UPDATE bot_users SET clicks=clicks+1 WHERE bot_id=? AND user_id=?",
                (self.data['id'], cb.from_user.id))
            user = await DB.fetchone(
                "SELECT clicks FROM bot_users WHERE bot_id=? AND user_id=?",
                (self.data['id'], cb.from_user.id))
            await cb.answer(f"👆 Кликов: {user['clicks']}")

    async def send_response(self, msg, data):
        if data.get('media_type') == 'photo':
            await msg.answer_photo(data['media_id'], caption=data['response'])
        elif data.get('media_type') == 'video':
            await msg.answer_video(data['media_id'], caption=data['response'])
        else:
            await msg.answer(data['response'])

    async def handle_button_click(self, msg, btn, cb=None):
        content = btn.get('content', '')
        if '|' in content:
            text, media = content.split('|', 1)
            if media.startswith('photo:'):
                await msg.answer_photo(media.split(':')[1], caption=text)
            elif media.startswith('video:'):
                await msg.answer_video(media.split(':')[1], caption=text)
        else:
            # Специальные кнопки для шаблонов
            if content == 'balance':
                user = await DB.fetchone(
                    "SELECT clicks FROM bot_users WHERE bot_id=? AND user_id=?",
                    (self.data['id'], msg.chat.id))
                refs = await DB.fetchone(
                    "SELECT COUNT(*) as c FROM bot_users WHERE bot_id=? AND ref_by=?",
                    (self.data['id'], msg.chat.id))
                await msg.answer(f"💰 Баланс: {user['clicks'] or 0}\n👥 Рефералов: {refs['c']}")
            elif content == 'link':
                await msg.answer(f"🔗 Твоя ссылка:\nhttps://t.me/{self.data['username']}?start={msg.chat.id}")
            elif content == 'refs':
                refs = await DB.fetchall(
                    "SELECT username FROM bot_users WHERE bot_id=? AND ref_by=?",
                    (self.data['id'], msg.chat.id))
                text = "👥 Твои рефералы:\n" + "\n".join(
                    [f"@{r['username']}" for r in refs]) if refs else "Пока нет рефералов"
                await msg.answer(text)
            else:
                await msg.answer(content or "Ответ не настроен")

        if cb:
            await cb.answer()

    async def run(self):
        await self.dp.start_polling(self.bot)


async def run_all_bots():
    while True:
        bots = await DB.fetchall("SELECT * FROM bots WHERE status=1")
        tasks = []
        for b in bots:
            try:
                child = ChildBot(dict(b))
                tasks.append(asyncio.create_task(child.run()))
            except Exception as e:
                print(f"Error starting bot {b['id']}: {e}")

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        await asyncio.sleep(60)