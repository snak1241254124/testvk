import asyncio
import time
import aiosqlite
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton
)
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.enums import ParseMode

# ================== НАСТРОЙКИ ==================
BOT_TOKEN = "8814476366:AAGt3NXYt39lf0DQzkS0W0fZSGUpwMHMvsA"
ADMIN_USERNAMES = ["snak777"]
BOT_NAME = "Nighttime_Luxury"
WELCOME_PHOTO = "https://i.ibb.co/B2ntPbd2/Gemini-Generated-Image-xgctg0xgctg0xgct.jpg"
REVIEWS_CHANNEL_URL = "https://t.me/+og7DdqlHyyA3NjAx"
ADMIN_IDS = []

# ================== ТЕКСТЫ ==================
TEXT_WELCOME = (
    f"<b>Добро пожаловать в {BOT_NAME}</b>\n\n"
    "Качество, честность и нормальный подход — вот на чём мы стоим.\n\n"
    "Выбирай нужный раздел:\n"
    "• Каталог — актуальные сорта\n"
    "• Корзина — твой выбор\n"
    "• Профиль — информация о тебе и заказы\n"
    "• Помощь — если есть вопросы\n"
    "• Отзывы — репутация и мнение клиентов\n\n"
    "После оформления заказа администратор напишет тебе в личку и скинет реквизиты."
)

TEXT_HELP = (
    f"<b>📌 ИНСТРУКЦИЯ ПО ОПЛАТЕ — {BOT_NAME}</b>\n\n"
    "⚠️ <b>Минимальная сумма заказа: 2 500 ₽.</b>\n"
    "<i>Если сумма вашей покупки меньше, все равно вносите 2 500 ₽ — на всю оставшуюся разницу мы добавим подарок к заказу! 🎁</i>\n\n"
    "═════════════════════\n"
    "<b>СПОСОБ 1. Оплата через веб-обменник</b>\n"
    "═════════════════════\n"
    "1️⃣ Перейдите на сайт: https://369change.com/exchange-SBERRUB-to-USDTTRC20/\n"
    "2️⃣ Введите сумму от <b>2 500 ₽</b>.\n"
    "3️⃣ В поле «Кошелек получателя» вставьте наш USDT TRC20 адрес:\n"
    "<code>TNM3Pt4J9eBb8642KzBZ8ByZTUj2udneta</code> <i>(USDT TRC20)</i>\n"
    "<code>UQDLsPxMjbyouok2ZKfmiGHg7UalWiPG10I7ZTJBVw2HFFXl</code> <i>(Gram (TON))</i>\n"
    "4️⃣ Укажите реквизиты вашей карты и перейдите к оплате.\n"
    "5️⃣ Переведите точную сумму по реквизитам и обязательно нажмите кнопку <b>«Я оплатил»</b> на сайте.\n\n"
    "📌 <i>Примечание: Обменник может запросить быструю верификацию карты (KYC).</i>\n\n"
    "═════════════════════\n"
    "<b>СПОСОБ 2. CryptoBot </b>\n"
    "═════════════════════\n"
    "Если не хотите проходить верификацию карты на сайте, используйте Telegram P2P:\n\n"
    "1️⃣ Откройте бота: @CryptoBot\n"
    "2️⃣ Нажмите <b>«P2P»</b> ➔ <b>«Купить»</b> ➔ выберите <b>USDT</b> или <b>TON</b>.\n"
    "3️⃣ Выберите удобный способ оплаты (СБП, Сбербанк, T-Банк).\n"
    "4️⃣ Выберите продавца с хорошим рейтингом и открывайте сделку на сумму от <b>2 500 ₽</b>.\n"
    "5️⃣ Переведите деньги продавцу по указанным реквизитам и нажмите <b>«Оплата отправлена»</b>.\n"
    "6️⃣ После получения криптовалюты свяжитесь с администратором для уточнения перевода на какой адрес.\n\n"
    "📸 <b>После оплаты обязательно пришлите чек или скриншот перевода в этот чат!</b>\n\n"
    "💬 По любым вопросам пишите администратору: https://t.me/Manager_Nighttime_luxury"
)

# ================== FSM ==================
class AdminStates(StatesGroup):
    waiting_name = State()
    waiting_price = State()
    waiting_desc = State()
    waiting_photo = State()
    waiting_stock = State()
    waiting_category = State()
    waiting_delete_id = State()
    waiting_edit_stock_id = State()
    waiting_edit_stock_qty = State()
    waiting_edit_price_id = State()
    waiting_edit_price_val = State()

class DisputeStates(StatesGroup):
    waiting_reason = State()

class AdminDispatchStates(StatesGroup):
    waiting_coordinates = State()
    waiting_photo = State()
    waiting_description = State()

# ================== ПРОВЕРКА АДМИНА ==================
def is_admin(user) -> bool:
    if not user:
        return False
    if user.id in ADMIN_IDS:
        return True
    if user.username and user.username.lower() in [u.lower() for u in ADMIN_USERNAMES]:
        return True
    return False

# ================== БАЗА ДАННЫХ ==================
async def init_db():
    async with aiosqlite.connect("shop.db") as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                price INTEGER NOT NULL,
                description TEXT,
                photo_file_id TEXT,
                stock INTEGER DEFAULT 0,
                category TEXT DEFAULT 'green',
                is_active INTEGER DEFAULT 1
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS cart (
                user_id INTEGER,
                product_id INTEGER,
                quantity INTEGER DEFAULT 1,
                PRIMARY KEY (user_id, product_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                phone TEXT,
                address TEXT,
                total INTEGER,
                status TEXT DEFAULT 'new',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                order_id INTEGER,
                product_id INTEGER,
                product_name TEXT,
                quantity INTEGER,
                price INTEGER
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS disputes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER,
                user_id INTEGER,
                reason TEXT,
                status TEXT DEFAULT 'open',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()

async def ensure_user(user_id: int, username: str, full_name: str):
    async with aiosqlite.connect("shop.db") as db:
        await db.execute(
            "INSERT INTO users (user_id, username, full_name) VALUES (?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET username=excluded.username, full_name=excluded.full_name",
            (user_id, username, full_name)
        )
        await db.commit()

async def get_products(active_only: bool = True):
    async with aiosqlite.connect("shop.db") as db:
        query = "SELECT id, name, price, description, photo_file_id, stock, category FROM products"
        if active_only:
            query += " WHERE is_active = 1"
        cursor = await db.execute(query)
        return await cursor.fetchall()

async def get_product(product_id: int):
    async with aiosqlite.connect("shop.db") as db:
        cursor = await db.execute(
            "SELECT id, name, price, description, photo_file_id, stock, category FROM products WHERE id = ?",
            (product_id,)
        )
        return await cursor.fetchone()

async def add_product(name: str, price: int, desc: str, photo_id: str | None, stock: int, category: str):
    async with aiosqlite.connect("shop.db") as db:
        cursor = await db.execute(
            "INSERT INTO products (name, price, description, photo_file_id, stock, category) VALUES (?, ?, ?, ?, ?, ?)",
            (name, price, desc, photo_id, stock, category)
        )
        await db.commit()
        return cursor.lastrowid

async def update_stock(product_id: int, new_stock: int):
    async with aiosqlite.connect("shop.db") as db:
        await db.execute("UPDATE products SET stock = ? WHERE id = ?", (new_stock, product_id))
        await db.commit()

async def update_price(product_id: int, new_price: int):
    async with aiosqlite.connect("shop.db") as db:
        await db.execute("UPDATE products SET price = ? WHERE id = ?", (new_price, product_id))
        await db.commit()

async def delete_product(product_id: int):
    async with aiosqlite.connect("shop.db") as db:
        await db.execute("DELETE FROM products WHERE id = ?", (product_id,))
        await db.execute("DELETE FROM cart WHERE product_id = ?", (product_id,))
        await db.commit()

async def get_cart(user_id: int):
    async with aiosqlite.connect("shop.db") as db:
        cursor = await db.execute(
            "SELECT product_id, quantity FROM cart WHERE user_id = ?", (user_id,)
        )
        return await cursor.fetchall()

async def add_to_cart(user_id: int, product_id: int, qty: int = 1):
    async with aiosqlite.connect("shop.db") as db:
        await db.execute("""
            INSERT INTO cart (user_id, product_id, quantity) VALUES (?, ?, ?)
            ON CONFLICT(user_id, product_id) DO UPDATE SET quantity = quantity + ?
        """, (user_id, product_id, qty, qty))
        await db.commit()

async def remove_from_cart(user_id: int, product_id: int):
    async with aiosqlite.connect("shop.db") as db:
        await db.execute("DELETE FROM cart WHERE user_id = ? AND product_id = ?", (user_id, product_id))
        await db.commit()

async def clear_cart(user_id: int):
    async with aiosqlite.connect("shop.db") as db:
        await db.execute("DELETE FROM cart WHERE user_id = ?", (user_id,))
        await db.commit()

async def create_order(user_id: int, phone: str, address: str, cart_items: list):
    total = 0
    async with aiosqlite.connect("shop.db") as db:
        for pid, qty in cart_items:
            prod = await get_product(pid)
            if prod:
                total += prod[2] * qty
        cursor = await db.execute(
            "INSERT INTO orders (user_id, phone, address, total, status) VALUES (?, ?, ?, ?, 'new')",
            (user_id, phone, address, total)
        )
        order_id = cursor.lastrowid
        for pid, qty in cart_items:
            prod = await get_product(pid)
            if prod:
                await db.execute(
                    "INSERT INTO order_items (order_id, product_id, product_name, quantity, price) VALUES (?, ?, ?, ?, ?)",
                    (order_id, pid, prod[1], qty, prod[2])
                )
        await db.commit()
        return order_id, total

async def get_user_orders(user_id: int):
    async with aiosqlite.connect("shop.db") as db:
        cursor = await db.execute(
            "SELECT id, total, status, created_at FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 10",
            (user_id,)
        )
        return await cursor.fetchall()

async def get_orders(status: str = None):
    async with aiosqlite.connect("shop.db") as db:
        query = """
            SELECT o.id, o.user_id, o.phone, o.address, o.total, o.status, o.created_at, u.username
            FROM orders o
            LEFT JOIN users u ON o.user_id = u.user_id
        """
        if status:
            query += " WHERE o.status = ? ORDER BY o.id DESC"
            cursor = await db.execute(query, (status,))
        else:
            query += " ORDER BY o.id DESC LIMIT 40"
            cursor = await db.execute(query)
        return await cursor.fetchall()

async def update_order_status(order_id: int, status: str):
    async with aiosqlite.connect("shop.db") as db:
        await db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
        await db.commit()

async def get_order_items(order_id: int):
    async with aiosqlite.connect("shop.db") as db:
        cursor = await db.execute(
            "SELECT product_name, quantity, price FROM order_items WHERE order_id = ?", (order_id,)
        )
        return await cursor.fetchall()

async def create_dispute(order_id: int, user_id: int, reason: str):
    async with aiosqlite.connect("shop.db") as db:
        cursor = await db.execute(
            "INSERT INTO disputes (order_id, user_id, reason, status) VALUES (?, ?, ?, 'open')",
            (order_id, user_id, reason)
        )
        await db.execute("UPDATE orders SET status = 'dispute' WHERE id = ?", (order_id,))
        await db.commit()
        return cursor.lastrowid

async def get_active_disputes():
    async with aiosqlite.connect("shop.db") as db:
        cursor = await db.execute("""
            SELECT d.id, d.order_id, d.user_id, d.reason, d.created_at, u.username
            FROM disputes d
            LEFT JOIN users u ON d.user_id = u.user_id
            WHERE d.status = 'open'
            ORDER BY d.id DESC
        """)
        return await cursor.fetchall()

async def update_dispute_status(dispute_id: int, status: str):
    async with aiosqlite.connect("shop.db") as db:
        await db.execute("UPDATE disputes SET status = ? WHERE id = ?", (status, dispute_id))
        await db.commit()

async def get_dispute(dispute_id: int):
    async with aiosqlite.connect("shop.db") as db:
        cursor = await db.execute("SELECT id, order_id, user_id, reason FROM disputes WHERE id = ?", (dispute_id,))
        return await cursor.fetchone()

# ================== МОНИТОРИНГ КОНСОЛИ ==================
async def console_status_logger(bot: Bot):
    while True:
        try:
            start_time = time.time()
            await bot.get_me()
            ping_ms = round((time.time() - start_time) * 1000, 2)
            print(f"🟢 [СТАТУС БОТА] Работает | Задержка API (Ping): {ping_ms} ms")
        except Exception as e:
            print(f"🔴 [СТАТУС БОТА] Ошибка связи: {e}")
        await asyncio.sleep(15)

# ================== КЛАВИАТУРЫ ==================
def main_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🛒 Каталог"), KeyboardButton(text="🧺 Корзина")],
            [KeyboardButton(text="👤 Профиль"), KeyboardButton(text="❓ Помощь")],
            [KeyboardButton(text="⚠️ Открыть диспут"), KeyboardButton(text="⭐ Отзывы")]
        ],
        resize_keyboard=True
    )

def category_choice_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🟢 Зеленая", callback_data="cat:green")],
        [InlineKeyboardButton(text="🟡 Желтая", callback_data="cat:yellow")],
        [InlineKeyboardButton(text="🔴 Красная", callback_data="cat:red")]
    ])

def catalog_kb(products):
    buttons = []
    for p in products:
        stock = p[5]
        category = p[6] if len(p) > 6 else 'green'
        
        cat_emoji = "🟢"
        if category == "yellow":
            cat_emoji = "🟡"
        elif category == "red":
            cat_emoji = "🔴"

        price_fmt = f"{p[2]:,}".replace(",", " ")
        if stock <= 0:
            status = "❌ [Sold Out]"
        elif stock <= 5:
            status = f"⚡ [Мало: {stock}г]"
        else:
            status = f"🔥 [{stock}г]"
            
        buttons.append([InlineKeyboardButton(
            text=f"{cat_emoji} {status} {p[1]} — {price_fmt} ₽",
            callback_data=f"prod:{p[0]}"
        )])
    buttons.append([InlineKeyboardButton(text="⭐ Отзывы нашей витрины", url=REVIEWS_CHANNEL_URL)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def product_kb(product_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛒 Добавить в корзину", callback_data=f"add:{product_id}")],
        [InlineKeyboardButton(text="⭐ Читать отзывы", url=REVIEWS_CHANNEL_URL)],
        [InlineKeyboardButton(text="⬅️ В каталог", callback_data="back_catalog")]
    ])

def select_qty_kb(product_id: int, stock: int):
    presets = [1, 2, 3, 5, 10]
    available = [q for q in presets if q <= stock]
    if stock <= 5:
        available = list(range(1, stock + 1))
        
    buttons = []
    row = []
    for q in available:
        row.append(InlineKeyboardButton(text=f"{q} г.", callback_data=f"add_qty:{product_id}:{q}"))
        if len(row) == 3:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    
    buttons.append([InlineKeyboardButton(text="⬅️ Назад к товару", callback_data=f"prod:{product_id}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def cart_kb(cart):
    buttons = []
    for pid, qty in cart:
        buttons.append([InlineKeyboardButton(
            text=f"❌ ×{qty} г.",
            callback_data=f"rm:{pid}"
        )])
    if cart:
        buttons.append([InlineKeyboardButton(text="✅ Оформить заказ", callback_data="checkout")])
        buttons.append([InlineKeyboardButton(text="🗑 Очистить", callback_data="clear")])
    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="back_catalog")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def confirm_buy_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Подтвердить покупку", callback_data="confirm_buy")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_catalog")]
    ])

def profile_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📜 Мои заказы", callback_data="my_orders")]
    ])

def admin_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Добавить товар", callback_data="admin:add")],
        [InlineKeyboardButton(text="📦 Список товаров", callback_data="admin:products")],
        [InlineKeyboardButton(text="🔢 Редактировать кол-во", callback_data="admin:edit_stock")],
        [InlineKeyboardButton(text="💵 Редактировать цену", callback_data="admin:edit_price")],
        [InlineKeyboardButton(text="🗑 Удалить товар", callback_data="admin:delete")],
        [InlineKeyboardButton(text="⚠️ Активные диспуты", callback_data="admin:disputes")],
        [InlineKeyboardButton(text="📋 Новые заказы", callback_data="admin:orders:new")],
        [InlineKeyboardButton(text="📋 Все заказы", callback_data="admin:orders:all")],
    ])

def order_status_kb(order_id: int, user_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Написать покупателю", url=f"tg://user?id={user_id}")],
        [InlineKeyboardButton(text="📍 Выслать заказ", callback_data=f"admin:dispatch:{order_id}")],
        [
            InlineKeyboardButton(text="❌ Отменить", callback_data=f"status:{order_id}:cancelled"),
            InlineKeyboardButton(text="✔️ Завершён", callback_data=f"status:{order_id}:completed"),
            InlineKeyboardButton(text="⚠️ Открыть диспут", callback_data=f"status:{order_id}:dispute")
        ]
    ])

def dispute_action_kb(dispute_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="❌ Закрыть диспут", callback_data=f"disp_act:close:{dispute_id}"),
            InlineKeyboardButton(text="🔄 Открыть заказ заново", callback_data=f"disp_act:reopen:{dispute_id}")
        ]
    ])

def user_orders_dispute_kb(orders):
    buttons = []
    for o in orders:
        buttons.append([InlineKeyboardButton(
            text=f"Заказ #{o[0]} ({o[1]} ₽) — {o[2]}",
            callback_data=f"select_disp_order:{o[0]}"
        )])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# ================== ХЭНДЛЕРЫ ==================
async def cmd_start(message: Message):
    await ensure_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    try:
        await message.answer_photo(
            photo=WELCOME_PHOTO,
            caption=TEXT_WELCOME,
            reply_markup=main_kb(),
            parse_mode=ParseMode.HTML
        )
    except Exception:
        await message.answer(
            TEXT_WELCOME,
            reply_markup=main_kb(),
            parse_mode=ParseMode.HTML
        )

async def cmd_admin(message: Message):
    if not is_admin(message.from_user):
        return
    if message.from_user.id not in ADMIN_IDS:
        ADMIN_IDS.append(message.from_user.id)
    await message.answer(f"🔧 Админ-панель — {BOT_NAME}", reply_markup=admin_kb())

async def show_catalog(message: Message):
    products = await get_products()
    if not products:
        await message.answer("Каталог пока пуст.")
        return
    
    text = (
        f"<b>✨ КАТАЛОГ {BOT_NAME} ✨</b>\n"
        f"<code>───────────────────</code>\n\n"
        f"Выбирай нужный сорт из списка ниже.\n"
        f"Каждый заказ упаковывается в надежный zip-lock.\n\n"
        f"📌 <i>Все позиции проходят строгий контроль качества перед выдачей.</i>\n"
        f"<code>───────────────────</code>"
    )
    await message.answer(text, reply_markup=catalog_kb(products), parse_mode=ParseMode.HTML)

async def show_reviews(message: Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐ Перейти в канал отзывов", url=REVIEWS_CHANNEL_URL)]
    ])
    text = (
        f"<b>⭐ ОТЗЫВЫ — {BOT_NAME}</b>\n"
        f"<code>───────────────────</code>\n\n"
        f"Мы ценим каждого клиента и дорожим своей репутацией!\n\n"
        f"Ознакомиться с детальными отзывами, оценками работы и фото от реальных покупателей вы можете в нашем официальном канале.\n\n"
        f"<code>───────────────────</code>"
    )
    await message.answer(text, reply_markup=kb, parse_mode=ParseMode.HTML)

async def show_product(callback: CallbackQuery):
    try:
        product_id = int(callback.data.split(":")[1])
        prod = await get_product(product_id)
        if not prod:
            await callback.answer("Товар не найден", show_alert=True)
            return
        
        p_id, name, price, desc, photo_id, stock, category = prod
        price_fmt = f"{price:,}".replace(",", " ")

        cat_emoji = "🟢"
        cat_name = "Зеленая"
        if category == "yellow":
            cat_emoji = "🟡"
            cat_name = "Желтая"
        elif category == "red":
            cat_emoji = "🔴"
            cat_name = "Красная"

        if stock > 10:
            stock_status = f"🟢 <b>В наличии</b> ({stock} г.)"
        elif 0 < stock <= 10:
            stock_status = f"🟠 <b>Заканчивается</b> ({stock} г.)"
        else:
            stock_status = "🔴 <b>Нет в наличии</b>"

        text = (
            f"✨ {cat_emoji} <b>{name.upper()}</b> ✨\n"
            f"<code>───────────────────</code>\n\n"
            f"📝 <b>Описание и эффект:</b>\n{desc}\n\n"
            f"📦 <b>Статус:</b> {stock_status}\n"
            f"💵 <b>Цена:</b> <code>{price_fmt} ₽</code> / г.\n\n"
            f"<code>───────────────────</code>"
        )
        
        try:
            await callback.message.delete()
        except Exception:
            pass

        if photo_id and str(photo_id).strip() and str(photo_id).lower() != "none":
            try:
                await callback.message.answer_photo(
                    photo=photo_id,
                    caption=text,
                    reply_markup=product_kb(p_id),
                    parse_mode=ParseMode.HTML
                )
            except Exception:
                await callback.message.answer(
                    text,
                    reply_markup=product_kb(p_id),
                    parse_mode=ParseMode.HTML
                )
        else:
            await callback.message.answer(
                text,
                reply_markup=product_kb(p_id),
                parse_mode=ParseMode.HTML
            )
        await callback.answer()
    except Exception as e:
        print(f"🔴 Ошибка в show_product: {e}")
        await callback.answer("Ошибка при открытии товара", show_alert=True)

async def choose_quantity(callback: CallbackQuery):
    try:
        product_id = int(callback.data.split(":")[1])
        prod = await get_product(product_id)
        if not prod or prod[5] <= 0:
            await callback.answer("❌ Этого сорта сейчас нет в наличии", show_alert=True)
            return
        
        stock = prod[5]
        text = (
            f"⚖️ <b>Выберите количество грамм для «{prod[1]}»:</b>\n\n"
            f"В наличии: <b>{stock} г.</b>"
        )
        
        if callback.message.caption:
            await callback.message.edit_caption(
                caption=text,
                reply_markup=select_qty_kb(product_id, stock),
                parse_mode=ParseMode.HTML
            )
        else:
            await callback.message.edit_text(
                text=text,
                reply_markup=select_qty_kb(product_id, stock),
                parse_mode=ParseMode.HTML
            )
        await callback.answer()
    except Exception as e:
        print(f"🔴 Ошибка в choose_quantity: {e}")
        await callback.answer("Ошибка при выборе количества", show_alert=True)

async def add_item_qty(callback: CallbackQuery):
    try:
        _, product_id_str, qty_str = callback.data.split(":")
        product_id = int(product_id_str)
        qty = int(qty_str)
        
        prod = await get_product(product_id)
        if not prod or prod[5] < qty:
            await callback.answer("❌ Запрошенного количества нет в наличии", show_alert=True)
            return
            
        await add_to_cart(callback.from_user.id, product_id, qty)
        await callback.answer(f"✅ Добавлено {qty} г. в корзину!", show_alert=True)
        await show_product(callback)
    except Exception as e:
        print(f"🔴 Ошибка в add_item_qty: {e}")
        await callback.answer("Ошибка при добавлении", show_alert=True)

async def show_cart(message: Message):
    cart = await get_cart(message.from_user.id)
    if not cart:
        await message.answer("Корзина пуста")
        return
    text = "<b>🧺 Твоя корзина:</b>\n\n"
    total = 0
    for pid, qty in cart:
        prod = await get_product(pid)
        if prod:
            cost = prod[2] * qty
            total += cost
            text += f"• {prod[1]} ×{qty} г. = {cost:,} ₽\n".replace(",", " ")
    text += f"\n<b>Итого: {total:,} ₽</b>".replace(",", " ")
    await message.answer(text, reply_markup=cart_kb(cart), parse_mode=ParseMode.HTML)

async def remove_item(callback: CallbackQuery):
    product_id = int(callback.data.split(":")[1])
    await remove_from_cart(callback.from_user.id, product_id)
    await callback.answer("Удалено")
    cart = await get_cart(callback.from_user.id)
    if not cart:
        await callback.message.edit_text("Корзина пуста")
        return
    text = "<b>🧺 Твоя корзина:</b>\n\n"
    total = 0
    for pid, qty in cart:
        prod = await get_product(pid)
        if prod:
            cost = prod[2] * qty
            total += cost
            text += f"• {prod[1]} ×{qty} г. = {cost:,} ₽\n".replace(",", " ")
    text += f"\n<b>Итого: {total:,} ₽</b>".replace(",", " ")
    await callback.message.edit_text(text, reply_markup=cart_kb(cart), parse_mode=ParseMode.HTML)

async def clear_cart_handler(callback: CallbackQuery):
    await clear_cart(callback.from_user.id)
    await callback.message.edit_text("Корзина пуста")
    await callback.answer()

async def start_checkout(callback: CallbackQuery):
    cart = await get_cart(callback.from_user.id)
    if not cart:
        await callback.answer("Корзина пуста", show_alert=True)
        return
    await callback.message.answer("Нажмите кнопку ниже для завершения оформления заказа:", reply_markup=confirm_buy_kb())
    await callback.answer()

async def process_confirm_buy(callback: CallbackQuery, bot: Bot):
    user = callback.from_user
    cart = await get_cart(user.id)
    if not cart:
        await callback.answer("Корзина пуста", show_alert=True)
        return

    order_id, total = await create_order(user.id, "", "", cart)
    await clear_cart(user.id)
    items = await get_order_items(order_id)
    items_text = "\n".join([f"• {n} ×{q} г. = {p * q:,} ₽".replace(",", " ") for n, q, p in items])
    username = f"@{user.username}" if user.username else f"ID: {user.id}"
    admin_text = (
        f"<b>🆕 Новый заказ #{order_id}</b> — {BOT_NAME}\n\n"
        f"👤 Покупатель: {username}\n\n"
        f"<b>Состав заказа:</b>\n{items_text}\n\n"
        f"<b>Сумма: {total:,} ₽</b>\n\n".replace(",", " ") +
        f"Напиши покупателю в личку и отправь реквизиты."
    )
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                admin_text,
                parse_mode=ParseMode.HTML,
                reply_markup=order_status_kb(order_id, user.id)
            )
        except Exception as e:
            print(f"Не удалось отправить админу {admin_id}: {e}")

    try:
        await callback.message.delete()
    except Exception:
        pass

    order_accepted_msg = (
        "✅ Заказ принят!\n\n"
        "Админ скоро напишет тебе в личные сообщения и отправит реквизиты для оплаты.\n"
        "В случае если администратор не написал вам в течение 2 часов, рекомендуется написать ему: https://t.me/Manager_Nighttime_luxury"
    )
    await callback.message.answer(order_accepted_msg, reply_markup=main_kb())
    await callback.answer()

async def show_profile(message: Message):
    user = message.from_user
    cart = await get_cart(user.id)
    text = (
        f"<b>👤 Твой профиль</b>\n\n"
        f"ID: <code>{user.id}</code>\n"
        f"Имя: {user.full_name}\n"
        f"Username: @{user.username or '—'}\n"
        f"В корзине: {sum(q for _, q in cart)} грамм."
    )
    await message.answer(text, reply_markup=profile_kb(), parse_mode=ParseMode.HTML)

async def show_my_orders(callback: CallbackQuery):
    orders = await get_user_orders(callback.from_user.id)
    if not orders:
        await callback.message.answer("У вас пока нет заказов.")
        await callback.answer()
        return

    text = "<b>📜 Ваши последние заказы:</b>\n\n"
    for o in orders:
        items = await get_order_items(o[0])
        items_str = ", ".join([f"{n} x{q} г." for n, q, _ in items])
        text += (
            f"📦 <b>Заказ #{o[0]}</b>\n"
            f"• Товары: {items_str}\n"
            f"• Сумма: {o[1]:,} ₽\n".replace(",", " ") +
            f"• Статус: <code>{o[2]}</code>\n"
            f"• Дата: {o[3]}\n"
            f"---------------------------\n"
        )
    await callback.message.answer(text, parse_mode=ParseMode.HTML)
    await callback.answer()

async def show_help(message: Message):
    await message.answer(TEXT_HELP, parse_mode=ParseMode.HTML)

async def back_to_catalog(callback: CallbackQuery):
    try:
        products = await get_products()
        try:
            await callback.message.delete()
        except Exception:
            pass
        text = (
            f"<b>✨ КАТАЛОГ {BOT_NAME} ✨</b>\n"
            f"<code>───────────────────</code>\n\n"
            f"Выбирай нужный сорт из списка ниже:\n\n"
            f"<code>───────────────────</code>"
        )
        await callback.message.answer(text, reply_markup=catalog_kb(products), parse_mode=ParseMode.HTML)
        await callback.answer()
    except Exception as e:
        print(f"🔴 Ошибка в back_to_catalog: {e}")
        await callback.answer()

# ================== ВЫСЫЛАНИЕ ЗАКАЗА АДМИНОМ ==================
async def admin_start_dispatch(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user):
        return
    order_id = int(callback.data.split(":")[2])
    await state.update_data(dispatch_order_id=order_id)
    await callback.message.answer(
        f"📍 <b>Оформление выдачи заказа #{order_id}</b>\n\n"
        f"Отправьте <b>координаты</b> места (текстом или геометкой):",
        parse_mode=ParseMode.HTML
    )
    await state.set_state(AdminDispatchStates.waiting_coordinates)
    await callback.answer()

async def admin_dispatch_coords(message: Message, state: FSMContext):
    if not is_admin(message.from_user):
        return
    coords = message.text if message.text else (
        f"{message.location.latitude}, {message.location.longitude}" if message.location else ""
    )
    if not coords:
        await message.answer("Пожалуйста, отправьте координаты текстом или геолокацией.")
        return
    await state.update_data(coords=coords)
    await message.answer("📸 Теперь отправьте <b>фотографию</b> места/клада:", parse_mode=ParseMode.HTML)
    await state.set_state(AdminDispatchStates.waiting_photo)

async def admin_dispatch_photo(message: Message, state: FSMContext):
    if not is_admin(message.from_user):
        return
    if not message.photo:
        await message.answer("Пожалуйста, отправьте именно фотографию.")
        return
    photo_id = message.photo[-1].file_id
    await state.update_data(photo_id=photo_id)
    await message.answer("📝 Введите <b>описание / инструкцию</b> к месту:", parse_mode=ParseMode.HTML)
    await state.set_state(AdminDispatchStates.waiting_description)

async def admin_dispatch_desc(message: Message, state: FSMContext, bot: Bot):
    if not is_admin(message.from_user):
        return
    description = message.text
    data = await state.get_data()
    order_id = data["dispatch_order_id"]
    coords = data["coords"]
    photo_id = data["photo_id"]

    async with aiosqlite.connect("shop.db") as db:
        cursor = await db.execute("SELECT user_id FROM orders WHERE id = ?", (order_id,))
        row = await cursor.fetchone()
        user_id = row[0] if row else None

    if not user_id:
        await message.answer("❌ Ошибка: заказ не найден в базе данных.")
        await state.clear()
        return

    await update_order_status(order_id, "shipped")

    user_text = (
        f"🎁 <b>Ваш заказ #{order_id} успешно выслан!</b>\n\n"
        f"📍 <b>Координаты:</b> <code>{coords}</code>\n\n"
        f"📝 <b>Описание:</b>\n{description}\n\n"
        f"<i>Если у вас возникнут проблемы, вы можете задействовать кнопку «⚠️ Открыть диспут» в меню.</i>"
    )

    try:
        await bot.send_photo(
            chat_id=user_id,
            photo=photo_id,
            caption=user_text,
            parse_mode=ParseMode.HTML
        )
        await message.answer(f"✅ Заказ #{order_id} выслан покупателю (ID: {user_id})!")
    except Exception as e:
        await message.answer(f"❌ Не удалось отправить сообщение покупателю: {e}")

    await state.clear()

# ================== ДИСПУТЫ ==================
async def start_dispute_process(message: Message, state: FSMContext):
    orders = await get_user_orders(message.from_user.id)
    if not orders:
        await message.answer("❌ У вас нет оформивших заказов для открытия диспута.")
        return
    
    await message.answer(
        "<b>⚠️ Открытие диспута</b>\n\nВыберите заказ, по которому хотите открыть спор (брак, ненаход и т.д.):",
        reply_markup=user_orders_dispute_kb(orders),
        parse_mode=ParseMode.HTML
    )

async def select_dispute_order(callback: CallbackQuery, state: FSMContext):
    order_id = int(callback.data.split(":")[1])
    await state.update_data(dispute_order_id=order_id)
    await callback.message.answer(
        f"Вы выбрали <b>Заказ #{order_id}</b>.\n\nОпишите проблему с заказом (укажите подробности):",
        parse_mode=ParseMode.HTML
    )
    await state.set_state(DisputeStates.waiting_reason)
    await callback.answer()

async def process_dispute_reason(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    order_id = data.get("dispute_order_id")
    reason = message.text
    user = message.from_user

    dispute_id = await create_dispute(order_id, user.id, reason)
    await state.clear()

    await message.answer("✅ Диспут успешно создан! Администратор уведомлен и рассмотрит вашу заявку.")

    username = f"@{user.username}" if user.username else f"ID: {user.id}"
    admin_text = (
        f"<b>⚠️ ОТКРЫТ НОВЫЙ ДИСПУТ #{dispute_id}</b>\n\n"
        f"📦 Заказ: #{order_id}\n"
        f"👤 Покупатель: {username}\n"
        f"📝 <b>Причина/Описание:</b>\n{reason}"
    )
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                admin_text,
                parse_mode=ParseMode.HTML,
                reply_markup=dispute_action_kb(dispute_id)
            )
        except Exception as e:
            print(f"Ошибка отправки уведомления о диспуте админу {admin_id}: {e}")

# ================== АДМИНУ: УПРАВЛЕНИЕ ДИСПУТАМИ ==================
async def admin_handle_dispute_action(callback: CallbackQuery, bot: Bot):
    if not is_admin(callback.from_user):
        return
    _, action, dispute_id = callback.data.split(":")
    dispute_id = int(dispute_id)
    disp = await get_dispute(dispute_id)
    if not disp:
        await callback.answer("Диспут не найден", show_alert=True)
        return

    order_id = disp[1]
    user_id = disp[2]

    if action == "close":
        await update_dispute_status(dispute_id, "closed")
        await update_order_status(order_id, "cancelled")
        await callback.message.edit_text(
            f"❌ Диспут #{dispute_id} по заказу #{order_id} закрыт.",
            parse_mode=ParseMode.HTML
        )
        try:
            await bot.send_message(user_id, f"❌ Ваш диспут по заказу #{order_id} был отклонен администратором.")
        except Exception:
            pass

    elif action == "reopen":
        await update_dispute_status(dispute_id, "closed")
        await update_order_status(order_id, "new")
        await callback.message.edit_text(
            f"🔄 Диспут #{dispute_id} обработан. Заказ #{order_id} переоткрыт на повторную отправку!",
            parse_mode=ParseMode.HTML
        )
        try:
            await bot.send_message(
                user_id,
                f"🔄 Ваш диспут по заказу #{order_id} рассмотрен! Заказ отправлен на повторную обработку/выдачу."
            )
        except Exception:
            pass
    await callback.answer()

# ================== АДМИН-ПАНЕЛЬ ХЭНДЛЕРЫ ==================
async def admin_callback(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user):
        await callback.answer("Нет доступа", show_alert=True)
        return
    data = callback.data

    if data == "admin:add":
        await callback.message.answer("Введи название сорта:")
        await state.set_state(AdminStates.waiting_name)
        await callback.answer()

    elif data == "admin:products":
        products = await get_products(active_only=False)
        if not products:
            await callback.message.answer("Товаров пока нет")
            return
        text = f"<b>Товары {BOT_NAME}:</b>\n\n"
        for p in products:
            status = "✅" if p[5] > 0 else "❌"
            cat = p[6] if len(p) > 6 else 'green'
            c_emoji = "🟢" if cat == "green" else ("🟡" if cat == "yellow" else "🔴")
            text += f"{c_emoji} {status} #{p[0]} <b>{p[1]}</b> — {p[2]:,} ₽ (остаток: {p[5]})\n".replace(",", " ")
        await callback.message.answer(text, parse_mode=ParseMode.HTML)
        await callback.answer()

    elif data == "admin:edit_stock":
        products = await get_products(active_only=False)
        if not products:
            await callback.message.answer("Товаров пока нет")
            await callback.answer()
            return
        text = "<b>Редактирование остатков</b>\n\nВведи ID товара:\n\n"
        for p in products:
            status = "✅" if p[5] > 0 else "❌"
            text += f"{status} #{p[0]} <b>{p[1]}</b> — остаток: {p[5]}\n"
        await callback.message.answer(text, parse_mode=ParseMode.HTML)
        await state.set_state(AdminStates.waiting_edit_stock_id)
        await callback.answer()

    elif data == "admin:edit_price":
        products = await get_products(active_only=False)
        if not products:
            await callback.message.answer("Товаров пока нет")
            await callback.answer()
            return
        text = "<b>Редактирование цены</b>\n\nВведи ID товара:\n\n"
        for p in products:
            text += f"#{p[0]} <b>{p[1]}</b> — цена: {p[2]:,} ₽\n".replace(",", " ")
        await callback.message.answer(text, parse_mode=ParseMode.HTML)
        await state.set_state(AdminStates.waiting_edit_price_id)
        await callback.answer()

    elif data == "admin:delete":
        await callback.message.answer(
            "Введи <b>ID товара</b>, который хочешь удалить:",
            parse_mode=ParseMode.HTML
        )
        await state.set_state(AdminStates.waiting_delete_id)
        await callback.answer()

    elif data == "admin:disputes":
        disputes = await get_active_disputes()
        if not disputes:
            await callback.message.answer("Активных диспутов нет.")
            await callback.answer()
            return
        for d in disputes:
            username = f"@{d[5]}" if d[5] else f"ID: {d[2]}"
            text = (
                f"<b>⚠️ Диспут #{d[0]}</b>\n"
                f"Заказ: <b>#{d[1]}</b>\n"
                f"Пользователь: {username}\n"
                f"Причина: {d[3]}\n"
                f"Дата: {d[4]}"
            )
            await callback.message.answer(text, parse_mode=ParseMode.HTML, reply_markup=dispute_action_kb(d[0]))
        await callback.answer()

    elif data.startswith("admin:orders:"):
        status = data.split(":")[2]
        orders = await get_orders(None if status == "all" else status)
        if not orders:
            await callback.message.answer("Заказов нет")
            await callback.answer()
            return
        for o in orders:
            items = await get_order_items(o[0])
            items_text = "\n".join([f"• {n} ×{q} г." for n, q, _ in items])
            username = f"@{o[7]}" if o[7] else f"ID: {o[1]}"
            text = (
                f"<b>Заказ #{o[0]}</b> | Статус: <code>{o[5]}</code>\n"
                f"Пользователь: {username}\n\n"
                f"<b>Состав заказа:</b>\n{items_text}\n\n"
                f"Сумма: <b>{o[4]:,} ₽</b>\n".replace(",", " ") +
                f"Дата: {o[6]}"
            )
            await callback.message.answer(
                text,
                parse_mode=ParseMode.HTML,
                reply_markup=order_status_kb(o[0], o[1])
            )
        await callback.answer()

async def admin_add_name(message: Message, state: FSMContext):
    if not is_admin(message.from_user):
        return
    await state.update_data(name=message.text)
    await message.answer("Цена (число):")
    await state.set_state(AdminStates.waiting_price)

async def admin_add_price(message: Message, state: FSMContext):
    if not is_admin(message.from_user):
        return
    if not message.text.isdigit():
        await message.answer("Введи только число")
        return
    await state.update_data(price=int(message.text))
    await message.answer("Описание сорта:")
    await state.set_state(AdminStates.waiting_desc)

async def admin_add_desc(message: Message, state: FSMContext):
    if not is_admin(message.from_user):
        return
    await state.update_data(desc=message.text)
    await message.answer("Отправь фото сорта или напиши «пропустить»:")
    await state.set_state(AdminStates.waiting_photo)

async def admin_add_photo(message: Message, state: FSMContext):
    if not is_admin(message.from_user):
        return
    photo_id = None
    if message.photo:
        photo_id = message.photo[-1].file_id
    elif message.text and message.text.lower() in ["пропустить", "skip", "-"]:
        photo_id = None
    else:
        await message.answer("Отправь фото или напиши «пропустить»")
        return
    await state.update_data(photo=photo_id)
    await message.answer("Количество на складе:")
    await state.set_state(AdminStates.waiting_stock)

async def admin_add_stock(message: Message, state: FSMContext):
    if not is_admin(message.from_user):
        return
    if not message.text.isdigit():
        await message.answer("Введи число")
        return
    await state.update_data(stock=int(message.text))
    await message.answer("Выберите категорию товара:", reply_markup=category_choice_kb())
    await state.set_state(AdminStates.waiting_category)

async def admin_add_category(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user):
        return
    category = callback.data.split(":")[1]
    data = await state.get_data()
    
    product_id = await add_product(
        data["name"], 
        data["price"], 
        data["desc"], 
        data.get("photo"), 
        data["stock"], 
        category
    )
    
    await callback.message.edit_text(f"✅ Сорт добавлен\nID: <code>{product_id}</code>\nКатегория: {category}", parse_mode=ParseMode.HTML)
    await state.clear()
    await callback.answer()

async def admin_edit_stock_id(message: Message, state: FSMContext):
    if not is_admin(message.from_user):
        return
    if not message.text.isdigit():
        await message.answer("Введи ID товара числом")
        return
    product_id = int(message.text)
    prod = await get_product(product_id)
    if not prod:
        await message.answer("Товар не найден")
        await state.clear()
        return
    await state.update_data(edit_product_id=product_id)
    await message.answer(f"Сорт: <b>{prod[1]}</b>\nТекущий остаток: <b>{prod[5]}</b>\nВведи новый остаток:", parse_mode=ParseMode.HTML)
    await state.set_state(AdminStates.waiting_edit_stock_qty)

async def admin_edit_stock_qty(message: Message, state: FSMContext):
    if not is_admin(message.from_user):
        return
    if not message.text.isdigit():
        await message.answer("Введи число")
        return
    data = await state.get_data()
    product_id = data["edit_product_id"]
    new_stock = int(message.text)
    await update_stock(product_id, new_stock)
    await message.answer("✅ Остаток обновлён")
    await state.clear()

async def admin_edit_price_id(message: Message, state: FSMContext):
    if not is_admin(message.from_user):
        return
    if not message.text.isdigit():
        await message.answer("Введи ID товара числом")
        return
    product_id = int(message.text)
    prod = await get_product(product_id)
    if not prod:
        await message.answer("Товар не найден")
        await state.clear()
        return
    await state.update_data(edit_product_id=product_id)
    await message.answer(f"Сорт: <b>{prod[1]}</b>\nТекущая цена: <b>{prod[2]:,} ₽</b>\nВведи новую цену:".replace(",", " "), parse_mode=ParseMode.HTML)
    await state.set_state(AdminStates.waiting_edit_price_val)

async def admin_edit_price_val(message: Message, state: FSMContext):
    if not is_admin(message.from_user):
        return
    if not message.text.isdigit():
        await message.answer("Введи число")
        return
    data = await state.get_data()
    product_id = data["edit_product_id"]
    new_price = int(message.text)
    await update_price(product_id, new_price)
    await message.answer("✅ Цена обновлена")
    await state.clear()

async def admin_delete_product(message: Message, state: FSMContext):
    if not is_admin(message.from_user):
        return
    if not message.text.isdigit():
        await message.answer("Введи ID товара")
        return
    product_id = int(message.text)
    prod = await get_product(product_id)
    if not prod:
        await message.answer("Товар не найден")
        await state.clear()
        return
    await delete_product(product_id)
    await message.answer(f"✅ Товар <b>{prod[1]}</b> удалён", parse_mode=ParseMode.HTML)
    await state.clear()

async def change_status(callback: CallbackQuery, bot: Bot):
    if not is_admin(callback.from_user):
        return
    _, order_id, status = callback.data.split(":")
    order_id = int(order_id)
    await update_order_status(order_id, status)
    
    status_names = {
        "completed": "✔️ Завершён",
        "cancelled": "❌ Отменён",
        "dispute": "⚠️ Открыт диспут"
    }
    
    await callback.message.reply(f"Статус заказа #{order_id} изменён → {status_names.get(status, status)}")
    
    if status == "dispute":
        await callback.message.answer(f"По заказу #{order_id} открыт диспут со стороны админа.")
    
    await callback.answer()

# ================== ЗАПУСК ==================
async def main():
    await init_db()
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    asyncio.create_task(console_status_logger(bot))

    dp.message.register(cmd_start, CommandStart())
    dp.message.register(cmd_admin, Command("admin"))
    dp.message.register(show_catalog, F.text == "🛒 Каталог")
    dp.message.register(show_cart, F.text == "🧺 Корзина")
    dp.message.register(show_profile, F.text == "👤 Профиль")
    dp.message.register(show_help, F.text == "❓ Помощь")
    dp.message.register(start_dispute_process, F.text == "⚠️ Открыть диспут")
    dp.message.register(show_reviews, F.text == "⭐ Отзывы")

    dp.callback_query.register(show_my_orders, F.data == "my_orders")
    dp.callback_query.register(show_product, F.data.startswith("prod:"))
    dp.callback_query.register(choose_quantity, F.data.startswith("add:"))
    dp.callback_query.register(add_item_qty, F.data.startswith("add_qty:"))
    dp.callback_query.register(remove_item, F.data.startswith("rm:"))
    dp.callback_query.register(clear_cart_handler, F.data == "clear")
    dp.callback_query.register(start_checkout, F.data == "checkout")
    dp.callback_query.register(process_confirm_buy, F.data == "confirm_buy")
    dp.callback_query.register(back_to_catalog, F.data == "back_catalog")
    
    dp.callback_query.register(select_dispute_order, F.data.startswith("select_disp_order:"))
    dp.message.register(process_dispute_reason, DisputeStates.waiting_reason)

    dp.callback_query.register(admin_start_dispatch, F.data.startswith("admin:dispatch:"))
    dp.message.register(admin_dispatch_coords, AdminDispatchStates.waiting_coordinates)
    dp.message.register(admin_dispatch_photo, AdminDispatchStates.waiting_photo)
    dp.message.register(admin_dispatch_desc, AdminDispatchStates.waiting_description)

    dp.callback_query.register(admin_callback, F.data.startswith("admin:"))
    dp.callback_query.register(change_status, F.data.startswith("status:"))
    dp.callback_query.register(admin_handle_dispute_action, F.data.startswith("disp_act:"))
    dp.callback_query.register(admin_add_category, F.data.startswith("cat:"))

    dp.message.register(admin_add_name, AdminStates.waiting_name)
    dp.message.register(admin_add_price, AdminStates.waiting_price)
    dp.message.register(admin_add_desc, AdminStates.waiting_desc)
    dp.message.register(admin_add_photo, AdminStates.waiting_photo)
    dp.message.register(admin_add_stock, AdminStates.waiting_stock)
    dp.message.register(admin_delete_product, AdminStates.waiting_delete_id)
    dp.message.register(admin_edit_stock_id, AdminStates.waiting_edit_stock_id)
    dp.message.register(admin_edit_stock_qty, AdminStates.waiting_edit_stock_qty)
    dp.message.register(admin_edit_price_id, AdminStates.waiting_edit_price_id)
    dp.message.register(admin_edit_price_val, AdminStates.waiting_edit_price_val)

    print(f"🟢 {BOT_NAME} запущен и готов к работе.")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
