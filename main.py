import asyncio
import logging
import os
from datetime import datetime
from aiohttp import web

from aiogram import Bot, Dispatcher
from aiogram.enums import ContentType
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
)
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# ================== LOGGING ==================
logging.basicConfig(level=logging.INFO)

# ================== CONFIG ==================
TOKEN = "8215971587:AAHEtcuxOkhEeKXBpUSlD69BR0TOPf_Qi44"# Replit Secrets
ADMIN_ID = 8427089093  # <-- BU YERGA O'Z IDINGNI QO'Y
CHANNEL_USERNAME = "FutbolNewsVideos"  # <-- BU YERGA O'Z KANAL USERNAME'NI QO'Y (@belgiisiz)
CHANNEL_ID = -1003866767642  # <-- KANAL ID

users = set()
banned_users = set()

VIDEOS = {
    "1-qism": "BAACAgIAAxkBAAMGaV31mXb2rldpT7iYqhgiaY-nj2MAAgmPAALZb_BKK2feE9pWhh04BA",
    "2-qism": "BAACAgIAAxkBAAIEfGnSGXASvVI89b-Ixc7hJuJnISK2AAIrjwAC2W_wSkY6pQKA6Ee2OwQ",
    "3-qism": "BAACAgIAAxkBAAMYaV4AARzjcXiIQXKf5vBKv7B-XRG8AAJojwAC2W_wSkJWa0o-MJt_OAQ",
    "4-qism": "BAACAgIAAxkBAAMbaV4BUArpjxGwHtz1KFUW1ldjYAQAAm-PAALZb_BKluWgSj-TSWU4BA",
}

bot = Bot(token=TOKEN)
dp = Dispatcher()

# ================== CHANNEL CHECK ==================
async def is_subscriber(user_id: int) -> bool:
    """Tekshiradi: user kanal a'zomi ekanmi"""
    try:
        member = await bot.get_chat_member(CHANNEL_ID, user_id)
        return member.status in ["member", "administrator", "creator"]
    except Exception as e:
        print(f"Obuna tekshirish xatosi: {e}")
        # Xatolik bo'lsa hamma odam videolarni ko'rishi mumkin (vaqtinchalik)
        return True

# ================== KEYBOARDS ==================
video_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="1-qism"), KeyboardButton(text="2-qism")],
        [KeyboardButton(text="3-qism"), KeyboardButton(text="4-qism")],
    ],
    resize_keyboard=True,
)

admin_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📊 Statistika"), KeyboardButton(text="📤 Xabar yuborish")],
        [KeyboardButton(text="📹 Media yuborish"), KeyboardButton(text="⛔ Ban/Unban")],
        [KeyboardButton(text="🔄 Reset"), KeyboardButton(text="❌ Panelni yopish")], 
    ],
    resize_keyboard=True,
)

# ================== STATES ==================
class Send(StatesGroup):
    all = State()
    media = State()
    ban = State()

# ================== COMMANDS ==================
@dp.message(Command("start"))
async def start(message: Message):
    if message.from_user.id in banned_users:
        return await message.answer("❌ Siz ban qilingan ekansiz")
    if not await is_subscriber(message.from_user.id):
        return await message.answer(
            f"❌ Videolarni ko'rish uchun avval kanalga obuna bo'ling: https://t.me/{CHANNEL_USERNAME}\n\nSo'ng /start ni qayta bosing"
        )
    users.add(message.from_user.id)
    await message.answer(
        "🎬 Qaysi qismini ko'rmoqchisiz? Tugmalardan tanlang 👇",
        reply_markup=video_keyboard,
    )


@dp.message(Command("admin"))
async def admin_panel(message: Message):
    if message.from_user.id != ADMIN_ID:
        return await message.answer("❌ Siz admin emassiz")

    await message.answer("🔧 Admin panel", reply_markup=admin_keyboard)

@dp.message(Command("getid"))
async def get_file_id(message: Message):
    """Admin uchun: video yuboring va File ID oling"""
    if message.from_user.id != ADMIN_ID:
        return await message.answer("❌ Siz admin emassiz")
    await message.answer("📎 Endi menga video yuboring va men File ID'sini qaytaraman")

@dp.message(Command("testid"))
async def test_channel_id(message: Message):
    """Kanal ID'sini olish"""
    if message.from_user.id != ADMIN_ID:
        return await message.answer("❌ Siz admin emassiz")
    if message.reply_to_message and message.reply_to_message.forward_from_chat:
        chat_id = message.reply_to_message.forward_from_chat.id
        await message.answer(f"📍 Kanal ID: `{chat_id}`")
    else:
        await message.answer("❌ Kanaldan post forward qiling va qayta /testid bosing")

@dp.message(lambda m: m.from_user.id == ADMIN_ID and (m.video or m.photo or m.audio))
async def extract_media_id(message: Message):
    """Admin videoni yuborganda File ID'sini ko'rsatadi"""
    if message.video:
        await message.answer(f"📹 Video File ID:\n\n`{message.video.file_id}`")
    elif message.photo:
        await message.answer(f"📷 Photo File ID:\n\n`{message.photo[-1].file_id}`")
    elif message.audio:
        await message.answer(f"🎵 Audio File ID:\n\n`{message.audio.file_id}`")

# ================== BUTTON HANDLER ==================
ADMIN_BUTTONS = [
    "📊 Statistika",
    "📤 Xabar yuborish",
    "📹 Media yuborish",
    "⛔ Ban/Unban",
    "🔄 Reset",
    "❌ Panelni yopish",
]

@dp.message(lambda m: m.text in VIDEOS or m.text in ADMIN_BUTTONS)
async def handle_buttons(message: Message, state: FSMContext):
    uid = message.from_user.id
    text = message.text

    if uid in banned_users:
        return await message.answer("❌ Siz ban qilingan ekansiz")

    # USER VIDEOS
    if text in VIDEOS:
        if not await is_subscriber(uid):
            return await message.answer(
                f"❌ Videolarni ko'rish uchun avval kanalga obuna bo'ling: https://t.me/{CHANNEL_USERNAME}\n\nSo'ng qayta urinib ko'ring"
            )
        users.add(uid)
        await message.answer_video(
            video=VIDEOS[text],
            caption=f"Mana siz tanlagan {text} 🎥",
        )
        return

    # ADMIN ACTIONS
    if uid != ADMIN_ID:
        return await message.answer("❌ Siz admin emassiz")

    if text == "📊 Statistika":
        await message.answer(
            f"👥 Foydalanuvchilar: {len(users)}\n⛔ Ban qilinganlar: {len(banned_users)}"
        )

    elif text == "📤 Xabar yuborish":
        await message.answer("✍️ Hamma userlarga yuboriladigan MATNNI yozing:")
        await state.set_state(Send.all)

    elif text == "📹 Media yuborish":
        await message.answer("📎 Media yuboring (video/photo/audio):")
        await state.set_state(Send.media)

    elif text == "⛔ Ban/Unban":
        await message.answer("✍️ Format: `123456789 ban` yoki `123456789 unban`")
        await state.set_state(Send.ban)

    elif text == "🔄 Reset":
        users.clear()
        banned_users.clear()
        await message.answer("✅ Barcha foydalanuvchilar va banlar tozalandi")

    elif text == "❌ Panelni yopish":
        await message.answer("🔒 Panel yopildi", reply_markup=ReplyKeyboardRemove())

# ================== BROADCAST TEXT ==================
@dp.message(Send.all)
async def broadcast_text(message: Message, state: FSMContext):
    for uid in users:
        if uid not in banned_users:
            try:
                await bot.send_message(uid, message.text)
            except:
                pass
    await message.answer("✅ Xabar yuborildi")
    await state.clear()

# ================== BROADCAST MEDIA ==================
@dp.message(Send.media)
async def broadcast_media(message: Message, state: FSMContext):
    send_func = None
    file_id = None

    if message.video:
        send_func = bot.send_video
        file_id = message.video.file_id
    elif message.photo:
        send_func = bot.send_photo
        file_id = message.photo[-1].file_id
    elif message.audio:
        send_func = bot.send_audio
        file_id = message.audio.file_id

    if not send_func:
        await message.answer("❌ Media topilmadi")
        return await state.clear()

    for uid in users:
        if uid not in banned_users:
            try:
                await send_func(uid, file_id)
            except:
                pass

    await message.answer("✅ Media yuborildi")
    await state.clear()

# ================== BAN / UNBAN ==================
@dp.message(Send.ban)
async def ban_unban(message: Message, state: FSMContext):
    try:
        parts = message.text.split()
        uid = int(parts[0])
        action = parts[1].lower()

        if action == "ban":
            banned_users.add(uid)
            await message.answer(f"✅ {uid} ban qilindi")
        elif action == "unban":
            banned_users.discard(uid)
            await message.answer(f"✅ {uid} unban qilindi")
        else:
            await message.answer("❌ Noto'g'ri buyruq")
    except:
        await message.answer("❌ Format xato. Misol: 123456789 ban")

    await state.clear()

# ================== ADMIN REPLY (matn + media) ==================
@dp.message(lambda message: message.from_user.id == ADMIN_ID and message.reply_to_message and message.content_type in [
    ContentType.TEXT,
    ContentType.PHOTO,
    ContentType.VIDEO,
    ContentType.AUDIO,
    ContentType.DOCUMENT,
    ContentType.STICKER,
    ContentType.VOICE,
    ContentType.ANIMATION,
    ContentType.VIDEO_NOTE,
    ContentType.CONTACT,
    ContentType.LOCATION,
    ContentType.VENUE,
])
async def admin_reply(message: Message):
    logging.info(f"admin_reply: from admin reply_to={message.reply_to_message.message_id} text={message.text!r} caption={message.caption!r} type={message.content_type}")

    original_text = message.reply_to_message.text or message.reply_to_message.caption or ""
    try:
        uid_line = [line for line in original_text.split("\n") if "ID:" in line][0]
        uid = int(uid_line.split(": ")[1])
    except Exception:
        return await message.answer("❌ Foydalanuvchi ID topilmadi")

    sent = False

    if message.text:
        try:
            await bot.send_message(uid, f"💬 Admindan javob:\n{message.text}")
            sent = True
        except Exception:
            await message.answer("❌ Matn yuborilmadi")

    send_func = None
    file_id = None

    if message.photo:
        send_func = bot.send_photo
        file_id = message.photo[-1].file_id
    elif message.video:
        send_func = bot.send_video
        file_id = message.video.file_id
    elif message.audio:
        send_func = bot.send_audio
        file_id = message.audio.file_id

    if send_func and file_id:
        try:
            await send_func(uid, file_id, caption="💬 Admindan javob")
            sent = True
        except Exception:
            await message.answer("❌ Media yuborilmadi")

    if sent:
        await message.answer("✅ Javob foydalanuvchiga yuborildi")

# ================== USER → ADMIN FORWARD ==================
@dp.message(lambda message: message.from_user.id != ADMIN_ID and message.content_type in [
    ContentType.TEXT,
    ContentType.PHOTO,
    ContentType.VIDEO,
    ContentType.AUDIO,
    ContentType.DOCUMENT,
    ContentType.STICKER,
    ContentType.VOICE,
    ContentType.ANIMATION,
    ContentType.VIDEO_NOTE,
    ContentType.CONTACT,
    ContentType.LOCATION,
    ContentType.VENUE,
])
async def forward_to_admin(message: Message):
    if message.from_user.id in banned_users:
        return
    if message.text and (message.text in VIDEOS or message.text in ADMIN_BUTTONS or message.text.startswith("/")):
        return

    logging.info(f"forward_to_admin: user={message.from_user.id} text={message.text!r} caption={message.caption!r} type={message.content_type}")

    users.add(message.from_user.id)

    username = (
        f"@{message.from_user.username}"
        if message.from_user.username
        else "username yo'q"
    )

    text = message.text or message.caption or "<matn yo'q>"
    if isinstance(message.date, datetime):
        timestamp = message.date.strftime("%d.%m.%Y %H:%M:%S")
    else:
        timestamp = datetime.fromtimestamp(message.date).strftime("%d.%m.%Y %H:%M:%S")

    admin_msg = (
        "📩 Yangi xabar\n"
        f"👤 ID: {message.from_user.id}\n"
        f"👤 Username: {username}\n"
        f"✍️ Matn: {text}\n"
        f"🕐 Vaqt: {timestamp}\n"
        "🔁 Javob berish uchun shu xabarga REPLY bos"
    )

    try:
        await bot.send_message(ADMIN_ID, admin_msg)
    except Exception as e:
        logging.error(f"Adminga xabar yuborishda xato: {e}")

    await message.answer(
        "✅ Xabaringiz qabul qilindi.\nAdmin tez orada javob beradi.",
        reply_markup=video_keyboard,
    )

# ================== HEALTH CHECK ==================
async def handle_health(request):
    return web.Response(text="OK")

async def main():
    app = web.Application()
    app.router.add_get("/", handle_health)

    runner = web.AppRunner(app)
    await runner.setup()

    port = int(os.environ.get("PORT", 5000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

    logging.info("Bot ishga tushdi 🚀")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
