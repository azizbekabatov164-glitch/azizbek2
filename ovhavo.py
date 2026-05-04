import os
import requests
import logging
from dotenv import load_dotenv
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# ================== .env fayldan ma'lumotlarni yuklash ==================
load_dotenv()  # .env faylidagi o'zgaruvchilarni yuklaydi

# Token va API kalitlarini yashirin holda olish
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
WEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

# Tekshirish: agar token yoki API kaliti topilmasa
if not TELEGRAM_TOKEN:
    raise ValueError("⚠️ Xatolik: TELEGRAM_BOT_TOKEN .env faylida topilmadi!")
if not WEATHER_API_KEY:
    raise ValueError("⚠️ Xatolik: OPENWEATHER_API_KEY .env faylida topilmadi!")

# Loglash sozlamalari
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", 
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ================== YORDAMCHI FUNKSIYALAR ==================
def get_weather_by_coords(lat: float, lon: float) -> str:
    """Koordinatalar bo'yicha ob-havo ma'lumotini olish"""
    url = f"http://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={WEATHER_API_KEY}&units=metric&lang=uz"
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        if response.status_code == 200:
            return format_weather_data(data)
        else:
            return f"❌ Xatolik: {data.get('message', 'Nomaʼlum xato')}"
    except Exception as e:
        logger.error(f"Ob-havo olishda xato: {e}")
        return f"❌ Xatolik yuz berdi: {str(e)}"

def get_weather_by_city(city_name: str) -> str:
    """Shahar nomi bo'yicha ob-havo ma'lumotini olish"""
    url = f"http://api.openweathermap.org/data/2.5/weather?q={city_name}&appid={WEATHER_API_KEY}&units=metric&lang=uz"
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        if response.status_code == 200:
            return format_weather_data(data)
        else:
            return f"❌ Xatolik: {data.get('message', 'Shahar topilmadi')}"
    except Exception as e:
        logger.error(f"Ob-havo olishda xato: {e}")
        return f"❌ Xatolik yuz berdi: {str(e)}"

def format_weather_data(data: dict) -> str:
    """Ob-havo ma'lumotlarini chiroyli formatlash"""
    city = data.get("name", "Nomaʼlum")
    country = data.get("sys", {}).get("country", "")
    temp = data.get("main", {}).get("temp", "N/A")
    feels_like = data.get("main", {}).get("feels_like", "N/A")
    humidity = data.get("main", {}).get("humidity", "N/A")
    wind_speed = data.get("wind", {}).get("speed", "N/A")
    description = data.get("weather", [{}])[0].get("description", "N/A")
    
    return (
        f"🌍 **{city} {country}**\n"
        f"🌡 Harorat: {temp}°C (Hisoblanayotgan: {feels_like}°C)\n"
        f"💧 Namlik: {humidity}%\n"
        f"💨 Shamol: {wind_speed} m/s\n"
        f"📝 Holat: {description.capitalize()}"
    )

# ================== BOT KOMANDALARI ==================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/start komandasi"""
    # Joylashuv tugmasi
    location_button = KeyboardButton(text="📍 Joylashuvimni yuborish", request_location=True)
    reply_markup = ReplyKeyboardMarkup(
        [[location_button]], resize_keyboard=True, one_time_keyboard=False
    )
    await update.message.reply_text(
        "👋 Assalomu alaykum! Men ob-havo botiman.\n\n"
        "📌 Ob-havoni bilish uchun:\n"
        "- Quyidagi tugma orqali joylashuvingizni yuboring\n"
        "- Yoki /weather Toshkent ko'rinishida shahar nomini yozing\n"
        "- Yoki oddiygina shahar nomini yozing",
        reply_markup=reply_markup
    )

async def weather_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/weather komandasi - agar parametr berilgan bo'lsa, shahar bo'yicha"""
    if context.args:
        # Shahar nomi berilgan
        city = " ".join(context.args)
        await update.message.reply_text(f"⏳ {city} shahri uchun ob-havo olinmoqda...")
        result = get_weather_by_city(city)
        await update.message.reply_text(result, parse_mode="Markdown")
    else:
        # Hech narsa berilmagan, foydalanuvchiga joylashuv yuborishni so'raymiz
        await update.message.reply_text(
            "📍 Iltimos, quyidagi tugma orqali joylashuvingizni yuboring.\n\n"
            "Yoki /weather ShaharNomi ko'rinishida shahar nomini yozing."
        )

async def handle_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Foydalanuvchi yuborgan lokatsiyani qayta ishlash"""
    location = update.message.location
    lat = location.latitude
    lon = location.longitude
    
    await update.message.reply_text(f"⏳ Sizning joylashuvingiz bo'yicha ob-havo olinmoqda...")
    result = get_weather_by_coords(lat, lon)
    await update.message.reply_text(result, parse_mode="Markdown")

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Oddiy matnli xabarlarni qayta ishlash (shahar nomi)"""
    text = update.message.text.strip()
    # Agar shahar nomi bo'lsa, ob-havoni ko'rsatish
    if text and not text.startswith("/"):
        await update.message.reply_text(f"⏳ {text} shahri uchun ob-havo olinmoqda...")
        result = get_weather_by_city(text)
        await update.message.reply_text(result, parse_mode="Markdown")

# ================== ASOSIY FUNKSIYA ==================
def main():
    """Botni ishga tushirish"""
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    # Komandalar
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("weather", weather_command))

    # Lokatsiya va matn handlerlari
    app.add_handler(MessageHandler(filters.LOCATION, handle_location))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    logger.info("Bot ishga tushdi...")
    print("✅ Bot muvaffaqiyatli ishga tushdi!")
    app.run_polling()

if __name__ == "__main__":
    main()
