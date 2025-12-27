from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)
import yt_dlp
import os
import uuid

TOKEN = "YOUR_TELEGRAM_BOT_TOKEN"

user_links = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Send me a video link (YouTube, Instagram, TikTok, Facebook, Threads)."
    )

async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    link = update.message.text
    user_links[update.effective_user.id] = link

    keyboard = [
        [
            InlineKeyboardButton("MP3 🎵", callback_data="mp3"),
            InlineKeyboardButton("MP4 🎬", callback_data="mp4"),
        ]
    ]

    await update.message.reply_text(
        "Choose format:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def handle_format(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    link = user_links.get(user_id)

    if not link:
        await query.edit_message_text("Link expired. Send again.")
        return

    format_choice = query.data
    file_id = str(uuid.uuid4())
    output_path = f"downloads/{file_id}"

    os.makedirs("downloads", exist_ok=True)

    if format_choice == "mp3":
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": output_path,
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        }
    else:
        ydl_opts = {
            "format": "best",
            "outtmpl": output_path + ".%(ext)s",
        }

    await query.edit_message_text("Downloading...")

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([link])

        if format_choice == "mp3":
            file_path = output_path + ".mp3"
            await context.bot.send_audio(chat_id=user_id, audio=open(file_path, "rb"))
        else:
            file_path = next(
                f for f in os.listdir("downloads") if f.startswith(file_id)
            )
            await context.bot.send_video(
                chat_id=user_id,
                video=open(f"downloads/{file_path}", "rb")
            )

    except Exception as e:
        await context.bot.send_message(chat_id=user_id, text=f"Error: {e}")

    finally:
        for f in os.listdir("downloads"):
            if f.startswith(file_id):
                os.remove(f"downloads/{f}")

def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link))
    app.add_handler(CallbackQueryHandler(handle_format))

    app.run_polling()

if __name__ == "__main__":
    main()
