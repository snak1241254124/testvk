#!/usr/bin/env python3
"""
Тестовый бот: проверяет онлайн на VK
Страница: https://vk.ru/09snak09
"""

import time
import logging
import os
import requests
from datetime import datetime, timezone, timedelta
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from telegram import Bot, Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import threading

# ==================== НАСТРОЙКИ ====================
TELEGRAM_TOKEN = "9038386316:AAFZLGjLyihMufDn5z6LI_v1XJvGcIMHxu8"
TARGET_USERNAMES = ["snak777", "jaydayoungan1"]

VK_URL = "https://vk.ru/09snak09"

LOG_FILE = "vk_test_logs.txt"
CHAT_ID_FILE = "saved_chat_id.txt"

MSK = timezone(timedelta(hours=3))
INTERVAL = 60  # секунды
# ===================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

bot = Bot(token=TELEGRAM_TOKEN)
target_chat_ids = []


def get_msk_now() -> str:
    return datetime.now(MSK).strftime("%d.%m %H:%M")


def load_chat_ids():
    global target_chat_ids
    if os.path.exists(CHAT_ID_FILE):
        try:
            with open(CHAT_ID_FILE, "r") as f:
                data = f.read().strip()
                if data:
                    target_chat_ids = [int(x) for x in data.split(",") if x.strip()]
            logger.info(f"Загружены chat_id: {target_chat_ids}")
        except Exception:
            pass


def save_chat_id(chat_id: int):
    global target_chat_ids
    if chat_id not in target_chat_ids:
        target_chat_ids.append(chat_id)
        with open(CHAT_ID_FILE, "w") as f:
            f.write(",".join(str(cid) for cid in target_chat_ids))
        logger.info(f"Сохранён chat_id: {chat_id}")


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    username = (user.username or "").lower()
    if username in [u.lower() for u in TARGET_USERNAMES]:
        save_chat_id(update.effective_chat.id)
        await update.message.reply_text(
            f"✅ Привет, @{username}!\nБот будет проверять онлайн на VK."
        )
    else:
        await update.message.reply_text("Бот только для @snak777 и @jaydayoungan1.")


async def any_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    username = (user.username or "").lower()
    if username in [u.lower() for u in TARGET_USERNAMES] and update.effective_chat.id not in target_chat_ids:
        save_chat_id(update.effective_chat.id)
        await update.message.reply_text("✅ Чат сохранён.")


def send_message(text: str):
    if not target_chat_ids:
        return
    for chat_id in target_chat_ids:
        try:
            url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
            payload = {"chat_id": chat_id, "text": text[:4000]}
            requests.post(url, json=payload, timeout=15)
        except Exception as e:
            logger.error(f"Ошибка отправки: {e}")


def create_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1280,720")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(30)
    return driver


def check_vk_online():
    driver = None
    try:
        driver = create_driver()
        driver.get(VK_URL)
        time.sleep(4)

        body = driver.find_element(By.TAG_NAME, "body").text.lower()

        if "онлайн" in body or "online" in body:
            return "🟢 Онлайн"
        else:
            return "⚪ Не онлайн (или статус скрыт)"

    except Exception as e:
        logger.exception("Ошибка проверки VK")
        return f"❌ Ошибка: {e}"
    finally:
        if driver:
            try:
                driver.quit()
            except Exception:
                pass


def monitoring_loop():
    logger.info("Мониторинг VK запущен")
    while True:
        if not target_chat_ids:
            logger.info("Жду /start ...")
            time.sleep(10)
            continue

        status = check_vk_online()
        now = get_msk_now()
        msg = f"VK проверка {now} MSK\n{status}\n{VK_URL}"
        logger.info(msg)
        send_message(msg)

        time.sleep(INTERVAL)


def main():
    load_chat_ids()

    application = Application.builder().token(TELEGRAM_TOKEN).build()
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, any_message))

    monitor_thread = threading.Thread(target=monitoring_loop, daemon=True)
    monitor_thread.start()

    logger.info("Бот запущен. Напиши /start")
    print("Бот запущен. Напиши ему /start")

    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
