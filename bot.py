import logging
import os
from dotenv import load_dotenv
import google.generativeai as genai
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)
from faq import SYSTEM_PROMPT

load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ["BOT_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(
    model_name="gemini-2.0-flash",
    system_instruction=SYSTEM_PROMPT,
)

# Әр пайдаланушы үшін chat session сақтаймыз
chat_sessions: dict = {}


def get_chat_session(user_id: int):
    if user_id not in chat_sessions:
        chat_sessions[user_id] = model.start_chat(history=[])
    return chat_sessions[user_id]


def get_main_keyboard() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("🕐 Жұмыс уақыты", callback_data="hours"),
            InlineKeyboardButton("📍 Мекен-жай", callback_data="address"),
        ],
        [
            InlineKeyboardButton("💰 Бағалар", callback_data="prices"),
            InlineKeyboardButton("📞 Байланыс", callback_data="contact"),
        ],
        [
            InlineKeyboardButton("📅 Жазылу", callback_data="appointment"),
            InlineKeyboardButton("👶 Балалар", callback_data="children"),
        ],
        [
            InlineKeyboardButton("🚨 Тіс ауырса", callback_data="emergency"),
            InlineKeyboardButton("💳 Жеңілдіктер", callback_data="discounts"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    welcome_text = (
        f"Сәлем, {user.first_name}! 👋\n\n"
        "🦷 *Ак Бер Стоматологиясына* қош келдіңіз!\n\n"
        "Мен сізге клиника туралы кез-келген сұраққа жауап бере аламын.\n"
        "Төмендегі батырмалардан таңдаңыз немесе тікелей сұрағыңызды жазыңыз:"
    )
    await update.message.reply_text(
        welcome_text,
        parse_mode="Markdown",
        reply_markup=get_main_keyboard(),
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    help_text = (
        "ℹ️ *Бот туралы*\n\n"
        "Мен Ак Бер стоматологиясының AI-чат-боты.\n\n"
        "Мынадай сұрақтарға жауап бере аламын:\n"
        "• Жұмыс уақыты мен мекен-жай\n"
        "• Қызметтер мен бағалар\n"
        "• Жазылу тәртібі\n"
        "• Балалар стоматологиясы\n"
        "• Жеңілдіктер мен акциялар\n"
        "• Жедел жәрдем\n\n"
        "Сұрағыңызды қазақша немесе орысша жазыңыз — жауап беремін! 🦷"
    )
    await update.message.reply_text(
        help_text,
        parse_mode="Markdown",
        reply_markup=get_main_keyboard(),
    )


CALLBACK_QUESTIONS = {
    "hours": "Жұмыс уақыты қандай?",
    "address": "Клиника қайда орналасқан? Мекен-жайды айт.",
    "prices": "Негізгі қызметтердің бағалары қандай?",
    "contact": "Байланыс нөмірлері мен Instagram қандай?",
    "appointment": "Қалай жазылуға болады?",
    "children": "Балаларды қабылдайсыздар ма? Нешінші жастан?",
    "emergency": "Тісім қатты ауырып тұр, не істеу керек?",
    "discounts": "Қандай жеңілдіктер бар?",
}


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    question = CALLBACK_QUESTIONS.get(query.data)
    if not question:
        return

    await query.message.reply_text("⏳ Жауап іздеп жатырмын...")

    try:
        chat = get_chat_session(query.from_user.id)
        response = chat.send_message(question)
        await query.message.reply_text(
            response.text,
            reply_markup=get_main_keyboard(),
        )
    except Exception as e:
        logger.error(f"Gemini error: {e}")
        await query.message.reply_text(
            "Кешіріңіз, қазір қиындық туды. Тікелей байланысыңыз: +7 (727) 123-45-67",
            reply_markup=get_main_keyboard(),
        )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_message = update.message.text
    user_id = update.effective_user.id

    await update.message.chat.send_action("typing")

    try:
        chat = get_chat_session(user_id)
        response = chat.send_message(user_message)
        await update.message.reply_text(
            response.text,
            reply_markup=get_main_keyboard(),
        )
    except Exception as e:
        logger.error(f"Gemini error for user {user_id}: {e}")
        await update.message.reply_text(
            "Кешіріңіз, қазір жауап бере алмай тұрмын. "
            "Тікелей байланысыңыз:\n📞 +7 (727) 123-45-67",
            reply_markup=get_main_keyboard(),
        )


def main() -> None:
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CallbackQueryHandler(button_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Ак Бер боты іске қосылды...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
