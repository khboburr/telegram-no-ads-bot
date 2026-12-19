"""No Ads Bot (2021, cleaned up in 2026).

Add the bot to a group as an admin with "Delete messages" permission.
It deletes messages that contain @usernames or t.me links (typical ads)
and warns the sender. The bot owner (ADMIN_ID) can still post links.
"""
import asyncio
import logging
import os
import sqlite3

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    MessageHandler,
    filters,
)

load_dotenv()
logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger(__name__)

ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))  # your own Telegram user id
DB_PATH = os.getenv("DB_PATH", "chats.db")
TELEGRAM_LIMIT = 4096

CONFIRM_KEYBOARD = InlineKeyboardMarkup(
    [[
        InlineKeyboardButton("Jo'natish", callback_data="broadcast:send"),
        InlineKeyboardButton("Bekor qilish", callback_data="broadcast:cancel"),
    ]]
)
MEDIA_PREFIX = {"rbr": "photo", "rbv": "video", "rba": "audio"}

CHAT_WORD = "groups"
LIST_BUTTON = "Show groups"
ADMIN_KEYBOARD = ReplyKeyboardMarkup([["Statistics"], [LIST_BUTTON]], resize_keyboard=True)


# ---------------------------------------------------------------------------
# Storage: every chat that talks to the bot, so the admin can see stats and
# send announcements. INSERT OR IGNORE keeps one row per chat.
# ---------------------------------------------------------------------------
def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS chats ("
            "chat_id INTEGER PRIMARY KEY, name TEXT, username TEXT)"
        )


def save_chat(chat_id, name, username):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO chats VALUES (?, ?, ?)", (chat_id, name, username)
        )


def all_chats():
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute(
            "SELECT chat_id, name, username FROM chats ORDER BY chat_id"
        ).fetchall()


def is_admin(update):
    user = update.effective_user
    return user is not None and user.id == ADMIN_ID


async def send_long(message, text):
    """Telegram rejects messages over 4096 characters, so send them in parts."""
    for start in range(0, len(text), TELEGRAM_LIMIT):
        await message.reply_text(text[start:start + TELEGRAM_LIMIT])


# ---------------------------------------------------------------------------
# Admin panel: statistics, list of chats, and broadcasts.
#   rbt <text>                  -> broadcast a text message
#   photo/video/audio with caption "rbr|rbv|rba <caption>" -> broadcast media
# The bot shows a preview with "Jo'natish" (send) / "Bekor qilish" (cancel).
# ---------------------------------------------------------------------------
async def send_content(bot, chat_id, kind, payload, caption=None, reply_markup=None):
    if kind == "text":
        await bot.send_message(chat_id, payload, reply_markup=reply_markup)
    elif kind == "photo":
        await bot.send_photo(chat_id, payload, caption=caption, reply_markup=reply_markup)
    elif kind == "video":
        await bot.send_video(chat_id, payload, caption=caption, reply_markup=reply_markup)
    elif kind == "audio":
        await bot.send_audio(chat_id, payload, caption=caption, reply_markup=reply_markup)


async def handle_admin_text(update, context):
    """Handle admin buttons. Returns True if the message was an admin command."""
    if not is_admin(update) or update.effective_chat.type != "private":
        return False
    text = update.message.text
    if text == "Statistics":
        await update.message.reply_text(
            f"📈Statistics:\n\nNumber of {CHAT_WORD} - {len(all_chats())}",
            reply_markup=ADMIN_KEYBOARD,
        )
    elif text == LIST_BUTTON:
        lines = [
            f"{chat_id} | {name or '-'} | {'@' + username if username else '-'}"
            for chat_id, name, username in all_chats()
        ]
        await send_long(update.message, "\n".join(lines) or "Empty")
    elif text.startswith("rbt "):
        context.bot_data["broadcast"] = ("text", text[4:], None)
        await update.message.reply_text(text[4:], reply_markup=CONFIRM_KEYBOARD)
    else:
        return False
    return True


async def admin_media(update, context):
    """Admin sends media with a rbr/rbv/rba caption to prepare a broadcast."""
    message = update.message
    caption = message.caption or ""
    kind = MEDIA_PREFIX.get(caption[:3])
    file_id = None
    if kind == "photo" and message.photo:
        file_id = message.photo[-1].file_id
    elif kind == "video" and message.video:
        file_id = message.video.file_id
    elif kind == "audio" and message.audio:
        file_id = message.audio.file_id

    if is_admin(update) and file_id:
        context.bot_data["broadcast"] = (kind, file_id, caption[4:])
        await send_content(
            context.bot, message.chat_id, kind, file_id, caption[4:], CONFIRM_KEYBOARD
        )
        return True
    return False


async def broadcast_button(update, context):
    query = update.callback_query
    await query.answer()
    if not is_admin(update):
        return
    await query.message.delete()
    pending = context.bot_data.pop("broadcast", None)
    if query.data == "broadcast:cancel" or pending is None:
        await context.bot.send_message(ADMIN_ID, "⬅️Back", reply_markup=ADMIN_KEYBOARD)
        return

    kind, payload, caption = pending
    sent = failed = 0
    for chat_id, _, _ in all_chats():
        try:
            await send_content(context.bot, chat_id, kind, payload, caption)
            sent += 1
        except TelegramError as error:
            failed += 1
            log.warning("Could not send to %s: %s", chat_id, error)
        await asyncio.sleep(0.05)  # stay under Telegram's flood limits
    await context.bot.send_message(
        ADMIN_ID, f"✅ Sent: {sent}\n❌ Failed: {failed}", reply_markup=ADMIN_KEYBOARD
    )


async def developer(update, context):
    await update.message.reply_text("👨‍💻: @bobur_khamzayev")


# ---------------------------------------------------------------------------
# Bot logic
# ---------------------------------------------------------------------------
def is_ad(text):
    """A message counts as an ad if it mentions a @username or a t.me link."""
    text = (text or "").lower()
    return "@" in text or "t.me" in text


async def start(update, context):
    chat = update.effective_chat
    if chat.type in ("group", "supergroup"):
        save_chat(chat.id, chat.title, chat.username)
    if is_admin(update) and chat.type == "private":
        await update.message.reply_text("Hi, I delete ads!", reply_markup=ADMIN_KEYBOARD)
    else:
        await update.message.reply_text("Hi, I delete ads!")


async def private_text(update, context):
    if not await handle_admin_text(update, context):
        await update.message.reply_text(
            "Hi, I delete ads! Add me to your group as an admin."
        )


async def private_media(update, context):
    await admin_media(update, context)


async def group_message(update, context):
    message = update.effective_message
    chat = update.effective_chat
    save_chat(chat.id, chat.title, chat.username)

    if message.from_user is None or is_admin(update):
        return
    if not is_ad(message.text or message.caption):
        return
    try:
        await message.delete()
    except TelegramError as error:
        log.warning("Cannot delete in %s (is the bot an admin?): %s", chat.id, error)
        return
    # The original message is gone, so send a new message instead of a reply.
    await context.bot.send_message(
        chat.id,
        f"{message.from_user.mention_html()} don't give ads😡😡😡!!!",
        parse_mode="HTML",
    )


def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise SystemExit("Set BOT_TOKEN in a .env file (see .env.example).")
    init_db()

    private = filters.ChatType.PRIVATE
    groups = filters.ChatType.GROUPS
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("developer", developer))
    app.add_handler(CallbackQueryHandler(broadcast_button, pattern="^broadcast:"))
    app.add_handler(MessageHandler(private & filters.TEXT & ~filters.COMMAND, private_text))
    app.add_handler(
        MessageHandler(private & (filters.PHOTO | filters.VIDEO | filters.AUDIO), private_media)
    )
    app.add_handler(MessageHandler(groups & (filters.TEXT | filters.CAPTION), group_message))
    app.run_polling()


if __name__ == "__main__":
    main()
