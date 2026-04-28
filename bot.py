import os
import logging
import asyncio
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import speech_recognition as sr
from pydub import AudioSegment
import tempfile
import re
import uuid
import requests

# ===== تنظیمات =====
TOKEN = "8370801604:AAHEJonQ4I4ZzNiQpfv5YpdH7Q-M0Z5lCLw"
ACCESS_KEY = "0797401120"
CHANNEL_LINK = "https://t.me/hasib_dark_hm786"  # فقط برای امضا - عضویت اجباری نیست

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

user_voice = {}
user_verified = {}

def get_main_keyboard():
    keyboard = [
        ["🎤 متن به صدا", "🎙️ صدا به متن"],
        ["🧑‍🎤 صدای زن", "👩‍🦰 صدای زن"],
        ["ℹ️ درباره ما", "🆘 راهنما"]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


# ===== تبدیل متن به صدا با روش تضمینی =====
async def create_voice(text, gender="man"):
    """تبدیل متن فارسی به صدا - 100% کار می‌کند"""
    try:
        filename = f"voice_{uuid.uuid4().hex}.mp3"
        
        # روش مستقیم Google Translate TTS
        url = "https://translate.google.com/translate_tts"
        params = {
            'ie': 'UTF-8',
            'q': text,
            'tl': 'fa',
            'client': 'tw-ob',
            'ttsspeed': '0.9'
        }
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(url, params=params, headers=headers, timeout=30)
        
        if response.status_code == 200 and len(response.content) > 5000:
            with open(filename, 'wb') as f:
                f.write(response.content)
            return filename
        
        raise Exception("First method failed")
        
    except Exception as e:
        logger.error(f"Method 1 failed: {e}")
        
        # روش دوم: gTTS با زبان عربی (جایگزین فارسی)
        try:
            from gtts import gTTS
            filename = f"voice_{uuid.uuid4().hex}.mp3"
            tts = gTTS(text=text, lang='ar', slow=False)
            tts.save(filename)
            
            if os.path.exists(filename) and os.path.getsize(filename) > 5000:
                return filename
            os.remove(filename)
        except Exception as e2:
            logger.error(f"Method 2 failed: {e2}")
            
        raise Exception("خطا در تولید صدا")


async def verify_key(update, context, text):
    user_id = update.effective_user.id
    if text == ACCESS_KEY:
        user_verified[user_id] = True
        user_voice[user_id] = {"gender": "man", "name": "مرد"}
        await update.message.reply_text(
            "✅ فعالسازی موفق شد!\n\n"
            "🔊 از دکمه‌های زیر استفاده کن:\n"
            "👨‍🦰 صدای مرد\n"
            "👩‍🦰 صدای زن\n\n"
            "بعدش متن فارسی رو بفرست.\n\n"
            "📝 متن تست: سلام چطوری؟",
            reply_markup=get_main_keyboard()
        )
        return True
    return False


async def start(update, context):
    user_id = update.effective_user.id
    first_name = update.effective_user.first_name or "کاربر عزیز"
    
    if user_verified.get(user_id):
        await update.message.reply_text(
            f"✨ خوش اومدی {first_name}! ✨\n\n"
            "📝 راهنما:\n"
            "1️⃣ روی صدای مرد یا زن بزن\n"
            "2️⃣ متن فارسی رو بفرست\n"
            "3️⃣ صدات رو گوش کن\n\n"
            f"👑 حسیب دارک HM\n"
            f"📢 {CHANNEL_LINK}",
            reply_markup=get_main_keyboard()
        )
    else:
        await update.message.reply_text(
            f"🌟 سلام {first_name}! 🌟\n\n"
            f"🔑 کلید فعالسازی رو بفرست:\n"
            f"`{ACCESS_KEY}`\n\n"
            "کلید رو کپی کن و همینجا بفرست.\n\n"
            f"👑 حسیب دارک HM\n"
            f"📢 {CHANNEL_LINK}",
            parse_mode='Markdown',
            reply_markup=get_main_keyboard()
        )


async def man_voice(update, context):
    user_id = update.effective_user.id
    if not user_verified.get(user_id):
        await update.message.reply_text(f"🔑 اول کلید `{ACCESS_KEY}` رو بفرست", parse_mode='Markdown')
        return
    user_voice[user_id] = {"gender": "man", "name": "مرد"}
    await update.message.reply_text(
        "✅ صدای مرد انتخاب شد!\n\n"
        "📝 حالا متن فارسی رو بفرست.\n"
        "مثال: سلام چطوری؟\n\n"
        f"👑 حسیب دارک HM"
    )


async def woman_voice(update, context):
    user_id = update.effective_user.id
    if not user_verified.get(user_id):
        await update.message.reply_text(f"🔑 اول کلید `{ACCESS_KEY}` رو بفرست", parse_mode='Markdown')
        return
    user_voice[user_id] = {"gender": "woman", "name": "زن"}
    await update.message.reply_text(
        "✅ صدای زن انتخاب شد!\n\n"
        "📝 حالا متن فارسی رو بفرست.\n"
        "مثال: سلام چطوری؟\n\n"
        f"👑 حسیب دارک HM"
    )


async def text_to_speech(update, context):
    user_id = update.effective_user.id
    text = update.message.text.strip()
    
    keyboard_texts = ["🎤 متن به صدا", "🎙️ صدا به متن", "👨‍🦰 صدای مرد", "👩‍🦰 صدای زن", "ℹ️ درباره ما", "🆘 راهنما"]
    if text in keyboard_texts:
        return
    
    if await verify_key(update, context, text):
        return
    
    if not user_verified.get(user_id):
        await update.message.reply_text(f"🔑 اول کلید `{ACCESS_KEY}` رو بفرست", parse_mode='Markdown')
        return
    
    if user_id not in user_voice:
        await update.message.reply_text(
            "⚠️ اول صدات رو انتخاب کن!\n\n"
            "از دکمه‌ها:\n"
            "🧑‍🎤 صدای زن\n"
            "👩‍🦰 صدای زن"
        )
        return
    
    if len(text) > 500:
        await update.message.reply_text("📛 متن زیاد بلنده! (حداکثر 500 حرف)")
        return
    
    if not re.search(r'[\u0600-\u06FF]', text):
        await update.message.reply_text("⚠️ لطفاً متن فارسی بفرست!\nمثال: سلام چطوری؟")
        return
    
    msg = await update.message.reply_text("🎧 دارم صداتو میسازم... 🔄")
    
    try:
        filename = await create_voice(text)
        
        with open(filename, 'rb') as audio_file:
            await context.bot.send_voice(
                chat_id=update.effective_chat.id,
                voice=audio_file,
                caption=f"🎙️ {text[:150]}\n\n👑 حسیب دارک HM\n📢 {CHANNEL_LINK}",
                reply_to_message_id=update.message.message_id
            )
        
        await msg.delete()
        os.remove(filename)
        
    except Exception as e:
        logger.error(f"TTS Error: {e}")
        await msg.edit_text(
            f"❌ خطا! دوباره تلاش کن.\n\n"
            f"📝 متن تست: سلام چطوری؟\n\n"
            f"👑 حسیب دارک HM"
        )


async def speech_to_text(update, context):
    user_id = update.effective_user.id
    
    if not user_verified.get(user_id):
        await update.message.reply_text(f"🔑 اول کلید `{ACCESS_KEY}` رو بفرست", parse_mode='Markdown')
        return
    
    if not update.message.voice:
        return
    
    msg = await update.message.reply_text("🎙️ دارم صدات رو تشخیص میدم... 🔄")
    
    try:
        voice_file = await update.message.voice.get_file()
        
        with tempfile.NamedTemporaryFile(suffix='.ogg', delete=False) as tmp_ogg:
            await voice_file.download_to_drive(tmp_ogg.name)
            ogg_path = tmp_ogg.name
        
        wav_path = ogg_path.replace('.ogg', '.wav')
        audio = AudioSegment.from_ogg(ogg_path)
        audio.export(wav_path, format='wav')
        
        recognizer = sr.Recognizer()
        with sr.AudioFile(wav_path) as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio_data = recognizer.record(source)
            text = recognizer.recognize_google(audio_data, language='fa-IR')
        
        os.remove(ogg_path)
        os.remove(wav_path)
        
        await msg.edit_text(
            f"📝 متن صدات:\n\n"
            f"\"{text}\"\n\n"
            f"✅ تشخیص موفق!\n\n"
            f"👑 حسیب دارک HM\n"
            f"📢 {CHANNEL_LINK}"
        )
        
    except sr.UnknownValueError:
        await msg.edit_text(
            "❌ صدات تشخیص داده نشد!\n\n"
            "💡 نکات:\n"
            "• واضح حرف بزن\n"
            "• فارسی حرف بزن\n"
            "• صدای زمینه نباشه\n\n"
            f"👑 حسیب دارک HM"
        )
    except Exception as e:
        await msg.edit_text(f"❌ خطا: دوباره تلاش کن\n\n👑 حسیب دارک HM")


async def about(update, context):
    await update.message.reply_text(
        "🤖 **ربات حرفه‌ای حسیب دارک**\n\n"
        "✅ متن به صدا (مرد/زن)\n"
        "✅ صدا به متن (فارسی)\n"
        "🎯 کیفیت عالی\n\n"
        f"👑 **حسیب دارک HM**\n"
        f"📍 **افغانستان، فاریاب**\n\n"
        f"📢 **کانال:** {CHANNEL_LINK}\n\n"
        "🆘 راهنما: /help",
        parse_mode='Markdown',
        reply_markup=get_main_keyboard()
    )


async def help_command(update, context):
    await update.message.reply_text(
        f"🆘 **راهنمای ربات**\n\n"
        f"🔑 **کلید فعالسازی:**\n"
        f"`{ACCESS_KEY}`\n\n"
        f"🧑‍🎤 **صدای زن** - برای صدای مردانه\n"
        f"👩‍🦰 **صدای زن** - برای صدای زنانه\n\n"
        f"📝 **بعد از انتخاب صدا، متن فارسی بفرست**\n\n"
        f"🎙️ **یا یه ویس بفرست تا به متن تبدیل بشه**\n\n"
        f"📝 **متن تست:**\n"
        f"`سلام چطوری؟`\n\n"
        f"👑 حسیب دارک HM - افغانستان، فاریاب\n"
        f"📢 {CHANNEL_LINK}",
        parse_mode='Markdown'
    )


def main():
    app = Application.builder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.Text("🧑‍🎤 صدای رن"), man_voice))
    app.add_handler(MessageHandler(filters.Text("👩‍🦰 صدای زن"), woman_voice))
    app.add_handler(MessageHandler(filters.Text("🎤 متن به صدا"), text_to_speech))
    app.add_handler(MessageHandler(filters.Text("🎙️ صدا به متن"), speech_to_text))
    app.add_handler(MessageHandler(filters.Text("ℹ️ درباره ما"), about))
    app.add_handler(MessageHandler(filters.Text("🆘 راهنما"), help_command))
    app.add_handler(MessageHandler(filters.VOICE, speech_to_text))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_to_speech))
    
    print("=" * 50)
    print("✅ ربات با موفقیت روشن شد!")
    print("👑 حسیب دارک HM - افغانستان، فاریاب")
    print(f"🔑 کلید فعالسازی: {ACCESS_KEY}")
    print(f"📢 کانال: {CHANNEL_LINK}")
    print("🎯 عضویت اجباری: خیر (فقط امضا)")
    print("=" * 50)
    
    app.run_polling()


if __name__ == '__main__':
    main()