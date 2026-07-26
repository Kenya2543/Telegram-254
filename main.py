#!/usr/bin/env python3
"""
main.py -- Telegram T-shirt sales bot
=======================================

FLOW
    /start -> pick language (flag buttons: English/Chinese/Russian/Arabic)
           -> catalog of 7 T-shirts, each showing price + stock
           -> tap a product -> Add to Cart / Buy Now
           -> /cart -> Checkout
           -> choose payment method: Card (Telegram/Stripe) or Cash on Delivery
           -> Card: native Telegram payment sheet -> on success, order saved
           -> COD: order saved immediately as "pending", no payment collected
           -> EITHER WAY: you (the seller) get a Telegram message with the
              order details, the moment the order is placed

REQUIRED ONE-TIME SETUP
    1. Create the bot: message @BotFather -> /newbot -> copy BOT_TOKEN.
    2. Connect Stripe: @BotFather -> /mybots -> your bot -> Payments ->
       Stripe -> connect account -> copy PAYMENT_PROVIDER_TOKEN.
       (Use the TEST token while developing.)
    3. Get YOUR chat id so the bot knows where to send order alerts:
       message @userinfobot (or any "get my id" bot) and copy the numeric
       id it shows you. That's ADMIN_CHAT_ID. It must be a chat the bot
       can message -- easiest is: message your own bot once first (any
       text), which lets it message you back.
    4. cp .env.example .env, fill in BOT_TOKEN / PAYMENT_PROVIDER_TOKEN /
       ADMIN_CHAT_ID.
    5. pip install -r requirements.txt
    6. python3 main.py

ASSUMPTIONS -- see also i18n.py's own docstring for translation caveats
    - Product catalog is 7 hardcoded T-shirts (PRODUCTS_SEED below),
      loaded into SQLite on first run so stock counts can be decremented
      as orders come in. Edit PRODUCTS_SEED and delete salesbot.db to
      reseed, or edit the `products` table directly for ongoing changes.
    - Prices are in whole US cents (1299 = $12.99); CURRENCY="USD" is
      fixed for the whole catalog -- see .env.example to change it.
    - Two payment methods only: Telegram/Stripe card payment, or Cash on
      Delivery (recorded as a pending order, no money collected by the
      bot). Add more methods by extending `payment_method_keyboard` and
      `button_router`.
    - "Buy Now" adds the item to the cart and jumps straight to the
      payment-method step -- it does not bypass the cart, it's just a
      shortcut into it.
    - Stock is decremented at the moment an order is placed (COD) or a
      card payment is confirmed (send_invoice pre_checkout). No
      "reserved while paying" hold -- a stock race between two
      simultaneous buyers of the last unit is possible; add row locking
      or a reservation table if that matters at your order volume.
    - Order alerts to you are always sent in English regardless of the
      buyer's chosen language, since you're the one reading them.
    - The Telegram command menu (the "/" button menu in-chat) is set via
      setMyCommands using each user's Telegram APP language, which is a
      separate setting from the in-bot language they pick with
      /language. Telegram doesn't let a bot show a different command
      menu per in-chat conversation state, only per app language -- this
      is a platform limitation, not a bug in this script.
"""

import logging
import os
import sqlite3
from contextlib import closing

from dotenv import load_dotenv
from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    Update,
    BotCommand,
)
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    PreCheckoutQueryHandler,
    MessageHandler,
    filters,
)

from i18n import LANGUAGES, DEFAULT_LANGUAGE, t

# ----------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------

load_dotenv()

BOT_TOKEN = os.environ["BOT_TOKEN"]
PAYMENT_PROVIDER_TOKEN = os.environ["PAYMENT_PROVIDER_TOKEN"]
ADMIN_CHAT_ID = int(os.environ["ADMIN_CHAT_ID"])  # where new-order alerts go (you)
CURRENCY = os.environ.get("CURRENCY", "USD")
DB_PATH = os.environ.get("SALESBOT_DB", "salesbot.db")

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("salesbot")

# ----------------------------------------------------------------------
# CATALOG SEED -- ASSUMPTION: 7 demo T-shirts, loaded into SQLite once.
# price_cents = price in whole cents. stock = units available.
# ----------------------------------------------------------------------

PRODUCTS_SEED = [
    ("tee-white-classic", "Classic White Tee", 1299, 25, "Soft 100% cotton, classic fit."),
    ("tee-black-graphic", "Black Graphic Tee", 1599, 18, "Bold front print, regular fit."),
    ("tee-navy-polo", "Navy Blue Polo Tee", 1999, 12, "Ribbed collar, breathable cotton pique."),
    ("tee-vintage-wash", "Vintage Wash Tee", 1750, 30, "Garment-dyed for a soft worn-in look."),
    ("tee-striped-crew", "Striped Crew Tee", 1499, 8, "Classic stripes, crew neckline."),
    ("tee-oversized-street", "Oversized Streetwear Tee", 2200, 20, "Drop-shoulder oversized fit."),
    ("tee-slim-vneck", "Slim Fit V-Neck Tee", 1675, 15, "Tailored slim cut, v-neckline."),
]


def fmt_price(cents: int) -> str:
    return f"${cents / 100:.2f}"  # ASSUMPTION: 2-decimal currency, see module docstring


# ----------------------------------------------------------------------
# STORAGE
# ----------------------------------------------------------------------

def init_db():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                language TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                price_cents INTEGER NOT NULL,
                stock INTEGER NOT NULL,
                description TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cart_items (
                user_id INTEGER NOT NULL,
                product_id TEXT NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY (user_id, product_id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT,
                total_cents INTEGER NOT NULL,
                currency TEXT NOT NULL,
                payment_method TEXT NOT NULL,          -- 'card' or 'cod'
                status TEXT NOT NULL,                  -- 'paid' or 'pending'
                items_summary TEXT NOT NULL,            -- human-readable line items, see note in save_order()
                telegram_payment_charge_id TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # seed products only if table is empty, so re-runs don't reset stock you've already sold down
        count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO products (id, name, price_cents, stock, description) VALUES (?, ?, ?, ?, ?)",
                PRODUCTS_SEED,
            )
        conn.commit()


def get_user_language(user_id: int) -> str:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        row = conn.execute("SELECT language FROM users WHERE user_id = ?", (user_id,)).fetchone()
    return row[0] if row else DEFAULT_LANGUAGE


def set_user_language(user_id: int, lang_code: str):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute(
            "INSERT INTO users (user_id, language) VALUES (?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET language = ?",
            (user_id, lang_code, lang_code),
        )
        conn.commit()


def get_all_products() -> list:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        rows = conn.execute(
            "SELECT id, name, price_cents, stock, description FROM products"
        ).fetchall()
    return [
        {"id": r[0], "name": r[1], "price_cents": r[2], "stock": r[3], "description": r[4]}
        for r in rows
    ]


def get_product(product_id: str) -> dict:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        row = conn.execute(
            "SELECT id, name, price_cents, stock, description FROM products WHERE id = ?",
            (product_id,),
        ).fetchone()
    if not row:
        return None
    return {"id": row[0], "name": row[1], "price_cents": row[2], "stock": row[3], "description": row[4]}


def decrement_stock(product_id: str, qty: int) -> bool:
    """Atomically reduce stock; returns False (no-op) if not enough stock left."""
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cur = conn.execute(
            "UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?",
            (qty, product_id, qty),
        )
        conn.commit()
        return cur.rowcount > 0


def cart_add(user_id: int, product_id: str, qty: int = 1):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute("""
            INSERT INTO cart_items (user_id, product_id, quantity)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, product_id) DO UPDATE SET quantity = quantity + ?
        """, (user_id, product_id, qty, qty))
        conn.commit()


def cart_get(user_id: int) -> list:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        rows = conn.execute(
            "SELECT product_id, quantity FROM cart_items WHERE user_id = ?", (user_id,)
        ).fetchall()
    return [{"product_id": pid, "quantity": qty} for pid, qty in rows]


def cart_clear(user_id: int):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute("DELETE FROM cart_items WHERE user_id = ?", (user_id,))
        conn.commit()


def save_order(user_id, username, total_cents, currency, payment_method, status,
                items_summary, charge_id=None) -> int:
    # ASSUMPTION: items_summary is a plain text snapshot (e.g. "Classic White Tee x2, Black Graphic Tee x1")
    # rather than a normalized order_items table -- simpler for a small catalog; add a proper
    # order_items table if you need per-line reporting later.
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cur = conn.execute(
            "INSERT INTO orders (user_id, username, total_cents, currency, payment_method, "
            "status, items_summary, telegram_payment_charge_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, username, total_cents, currency, payment_method, status, items_summary, charge_id),
        )
        conn.commit()
        return cur.lastrowid


# ----------------------------------------------------------------------
# UI HELPERS
# ----------------------------------------------------------------------

def language_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(f"{info['flag']} {info['name']}", callback_data=f"lang:{code}")]
        for code, info in LANGUAGES.items()
    ]
    return InlineKeyboardMarkup(rows)


def catalog_keyboard(lang: str) -> InlineKeyboardMarkup:
    rows = []
    for p in get_all_products():
        if p["stock"] > 0:
            label = f"{p['name']} -- {fmt_price(p['price_cents'])}"
        else:
            label = f"{p['name']} -- {t(lang, 'label_out_of_stock')}"
        rows.append([InlineKeyboardButton(label, callback_data=f"view:{p['id']}")])
    return InlineKeyboardMarkup(rows)


def product_detail_keyboard(lang: str, product_id: str, in_stock: bool) -> InlineKeyboardMarkup:
    rows = []
    if in_stock:
        rows.append([InlineKeyboardButton(t(lang, "btn_add_to_cart"), callback_data=f"add:{product_id}")])
        rows.append([InlineKeyboardButton(t(lang, "btn_buy_now"), callback_data=f"buynow:{product_id}")])
    rows.append([InlineKeyboardButton(t(lang, "btn_back_to_catalog"), callback_data="catalog")])
    return InlineKeyboardMarkup(rows)


def cart_keyboard(lang: str, has_items: bool) -> InlineKeyboardMarkup:
    rows = []
    if has_items:
        rows.append([InlineKeyboardButton(t(lang, "btn_checkout"), callback_data="checkout")])
        rows.append([InlineKeyboardButton(t(lang, "btn_clear_cart"), callback_data="clear_cart")])
    rows.append([InlineKeyboardButton(t(lang, "btn_browse_catalog"), callback_data="catalog")])
    return InlineKeyboardMarkup(rows)


def payment_method_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t(lang, "btn_pay_card"), callback_data="pay:card")],
        [InlineKeyboardButton(t(lang, "btn_cod"), callback_data="pay:cod")],
    ])


def render_product_detail(lang: str, product: dict) -> str:
    stock_line = (
        f"{t(lang, 'label_in_stock')}: {product['stock']}"
        if product["stock"] > 0 else t(lang, "label_out_of_stock")
    )
    return (
        f"*{product['name']}*\n{product['description']}\n\n"
        f"{t(lang, 'label_price')}: {fmt_price(product['price_cents'])}\n"
        f"{stock_line}"
    )


def render_cart_text(lang: str, user_id: int) -> tuple:
    items = cart_get(user_id)
    if not items:
        return t(lang, "cart_empty"), 0
    lines = [t(lang, "cart_title")]
    total = 0
    for item in items:
        product = get_product(item["product_id"])
        if not product:
            continue
        line_total = product["price_cents"] * item["quantity"]
        total += line_total
        lines.append(f"  {product['name']} x{item['quantity']} -- {fmt_price(line_total)}")
    lines.append(f"\n*{t(lang, 'label_total')}: {fmt_price(total)}*")
    return "\n".join(lines), total


def build_invoice_prices(user_id: int) -> list:
    prices = []
    for item in cart_get(user_id):
        product = get_product(item["product_id"])
        if not product:
            continue
        prices.append(LabeledPrice(
            label=f"{product['name']} x{item['quantity']}",
            amount=product["price_cents"] * item["quantity"],
        ))
    return prices


def items_summary_text(user_id: int) -> str:
    parts = []
    for item in cart_get(user_id):
        product = get_product(item["product_id"])
        if product:
            parts.append(f"{product['name']} x{item['quantity']}")
    return ", ".join(parts)


# ----------------------------------------------------------------------
# HANDLERS
# ----------------------------------------------------------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(t(DEFAULT_LANGUAGE, "choose_language"), reply_markup=language_keyboard())


async def language_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(t(DEFAULT_LANGUAGE, "choose_language"), reply_markup=language_keyboard())


async def catalog_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_language(update.effective_user.id)
    await update.message.reply_text(t(lang, "catalog_title"), reply_markup=catalog_keyboard(lang))


async def cart_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_language(update.effective_user.id)
    text, total = render_cart_text(lang, update.effective_user.id)
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=cart_keyboard(lang, total > 0))


async def checkout_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_language(update.effective_user.id)
    await prompt_payment_method(lang, update.effective_user.id, update, context)


async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_language(update.effective_user.id)
    items = cart_get(update.effective_user.id)
    if not items:
        await update.message.reply_text(t(lang, "nothing_to_cancel"))
        return
    cart_clear(update.effective_user.id)
    await update.message.reply_text(t(lang, "cancel_done"))


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_language(update.effective_user.id)
    await update.message.reply_text(t(lang, "help_text"))


async def button_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    data = query.data
    lang = get_user_language(user_id)

    if data.startswith("lang:"):
        lang_code = data.split(":", 1)[1]
        set_user_language(user_id, lang_code)
        await query.edit_message_text(t(lang_code, "welcome"))
        await context.bot.send_message(
            chat_id=user_id, text=t(lang_code, "catalog_title"), reply_markup=catalog_keyboard(lang_code)
        )

    elif data == "catalog":
        await query.edit_message_text(t(lang, "catalog_title"), reply_markup=catalog_keyboard(lang))

    elif data.startswith("view:"):
        product = get_product(data.split(":", 1)[1])
        if not product:
            await query.edit_message_text(t(lang, "catalog_title"), reply_markup=catalog_keyboard(lang))
            return
        await query.edit_message_text(
            render_product_detail(lang, product),
            parse_mode="Markdown",
            reply_markup=product_detail_keyboard(lang, product["id"], product["stock"] > 0),
        )

    elif data.startswith("add:") or data.startswith("buynow:"):
        product_id = data.split(":", 1)[1]
        product = get_product(product_id)
        if not product or product["stock"] <= 0:
            await query.edit_message_text(
                t(lang, "item_out_of_stock", name=product["name"] if product else "")
            )
            return
        # cap quantity added at remaining stock (simple demo rule: cart qty for this
        # item can never exceed current stock)
        existing = next((i for i in cart_get(user_id) if i["product_id"] == product_id), None)
        current_qty = existing["quantity"] if existing else 0
        if current_qty + 1 > product["stock"]:
            await query.edit_message_text(t(lang, "only_n_left", n=product["stock"]))
            return
        cart_add(user_id, product_id, qty=1)

        if data.startswith("buynow:"):
            await prompt_payment_method(lang, user_id, update, context)
        else:
            await query.edit_message_text(
                t(lang, "added_to_cart", name=product["name"]),
                parse_mode="Markdown",
                reply_markup=cart_keyboard(lang, True),
            )

    elif data == "clear_cart":
        cart_clear(user_id)
        await query.edit_message_text(t(lang, "cancel_done"), reply_markup=cart_keyboard(lang, False))

    elif data == "checkout":
        await prompt_payment_method(lang, user_id, update, context)

    elif data == "pay:card":
        await send_invoice_to_user(lang, user_id, update, context)

    elif data == "pay:cod":
        await place_cod_order(lang, user_id, update, context)


async def prompt_payment_method(lang: str, user_id: int, update: Update, context: ContextTypes.DEFAULT_TYPE):
    text, total = render_cart_text(lang, user_id)
    if total == 0:
        target = update.message or update.callback_query.message
        await target.reply_text(t(lang, "cart_empty_checkout"))
        return
    target = update.message or update.callback_query.message
    await target.reply_text(
        f"{text}\n\n{t(lang, 'choose_payment_method')}",
        parse_mode="Markdown",
        reply_markup=payment_method_keyboard(lang),
    )


async def send_invoice_to_user(lang: str, user_id: int, update: Update, context: ContextTypes.DEFAULT_TYPE):
    prices = build_invoice_prices(user_id)
    if not prices:
        target = update.message or update.callback_query.message
        await target.reply_text(t(lang, "cart_empty_checkout"))
        return
    await context.bot.send_invoice(
        chat_id=user_id,
        title="Order",
        description=items_summary_text(user_id),
        payload=f"order-for-{user_id}",
        provider_token=PAYMENT_PROVIDER_TOKEN,
        currency=CURRENCY,
        prices=prices,
        need_shipping_address=False,  # ASSUMPTION: no shipping collection, see module docstring
        need_name=True,
        need_email=True,
        need_phone_number=True,  # useful for delivery coordination on clothing orders
    )


async def place_cod_order(lang: str, user_id: int, update: Update, context: ContextTypes.DEFAULT_TYPE):
    items = cart_get(user_id)
    target = update.message or update.callback_query.message
    if not items:
        await target.reply_text(t(lang, "cart_empty_checkout"))
        return

    # verify + reserve stock for every line before committing the order
    for item in items:
        product = get_product(item["product_id"])
        if not product or product["stock"] < item["quantity"]:
            await target.reply_text(t(lang, "item_out_of_stock", name=product["name"] if product else ""))
            return
    for item in items:
        decrement_stock(item["product_id"], item["quantity"])

    _, total = render_cart_text(lang, user_id)
    summary = items_summary_text(user_id)
    user = update.effective_user
    order_id = save_order(
        user_id=user_id, username=user.username, total_cents=total, currency=CURRENCY,
        payment_method="cod", status="pending", items_summary=summary,
    )
    cart_clear(user_id)
    await target.reply_text(t(lang, "order_placed_cod", order_id=order_id, total=fmt_price(total)))
    await notify_admin(context, order_id, user, total, summary, "Cash on Delivery")


async def handle_pre_checkout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Answered within 10s, right before Telegram charges the card.
    Re-checks stock here (not just when the cart was built) since time
    may have passed since the invoice was sent.
    """
    query = update.pre_checkout_query
    user_id = query.from_user.id
    for item in cart_get(user_id):
        product = get_product(item["product_id"])
        if not product or product["stock"] < item["quantity"]:
            await query.answer(ok=False, error_message="Sorry, an item in your cart just sold out.")
            return
    await query.answer(ok=True)


async def handle_successful_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    payment = update.message.successful_payment
    user = update.effective_user
    user_id = user.id
    lang = get_user_language(user_id)

    summary = items_summary_text(user_id)
    for item in cart_get(user_id):
        decrement_stock(item["product_id"], item["quantity"])

    order_id = save_order(
        user_id=user_id, username=user.username, total_cents=payment.total_amount,
        currency=payment.currency, payment_method="card", status="paid",
        items_summary=summary, charge_id=payment.telegram_payment_charge_id,
    )
    cart_clear(user_id)
    await update.message.reply_text(
        t(lang, "payment_received", order_id=order_id, total=fmt_price(payment.total_amount))
    )
    await notify_admin(context, order_id, user, payment.total_amount, summary, "Card (paid)")


async def notify_admin(context: ContextTypes.DEFAULT_TYPE, order_id: int, user, total_cents: int,
                        items_summary: str, payment_method: str):
    # ASSUMPTION: always in English -- see module docstring
    handle = f"@{user.username}" if user.username else f"id {user.id}"
    text = (
        f"🆕 New order #{order_id}\n"
        f"From: {user.full_name} ({handle})\n"
        f"Items: {items_summary}\n"
        f"Total: {fmt_price(total_cents)}\n"
        f"Payment: {payment_method}"
    )
    await context.bot.send_message(chat_id=ADMIN_CHAT_ID, text=text)


# ----------------------------------------------------------------------
# COMMAND MENU -- see module docstring note on language_code scoping
# ----------------------------------------------------------------------

def commands_for(lang_code: str) -> list:
    labels = {
        "en": [("catalog", "Browse T-shirts"), ("cart", "View your cart"),
               ("checkout", "Pay for your cart"), ("cancel", "Clear cart / cancel order"),
               ("language", "Change language"), ("help", "Show help")],
        "zh": [("catalog", "浏览T恤"), ("cart", "查看购物车"),
               ("checkout", "结算"), ("cancel", "清空购物车/取消订单"),
               ("language", "更改语言"), ("help", "帮助")],
        "ru": [("catalog", "Каталог футболок"), ("cart", "Ваша корзина"),
               ("checkout", "Оформить заказ"), ("cancel", "Очистить корзину / отменить"),
               ("language", "Сменить язык"), ("help", "Помощь")],
        "ar": [("catalog", "تصفح القمصان"), ("cart", "عرض السلة"),
               ("checkout", "الدفع"), ("cancel", "إفراغ السلة / إلغاء الطلب"),
               ("language", "تغيير اللغة"), ("help", "مساعدة")],
    }
    return [BotCommand(cmd, desc) for cmd, desc in labels.get(lang_code, labels["en"])]


async def post_init(application: Application):
    await application.bot.set_my_commands(commands_for("en"))  # default/fallback menu
    for code in LANGUAGES:
        await application.bot.set_my_commands(commands_for(code), language_code=code)
    logger.info("Command menus set for: default + %s", ", ".join(LANGUAGES))


# ----------------------------------------------------------------------
# ENTRYPOINT
# ----------------------------------------------------------------------

def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).post_init(post_init).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("language", language_command))
    app.add_handler(CommandHandler("catalog", catalog_command))
    app.add_handler(CommandHandler("cart", cart_command))
    app.add_handler(CommandHandler("checkout", checkout_command))
    app.add_handler(CommandHandler("cancel", cancel_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CallbackQueryHandler(button_router))
    app.add_handler(PreCheckoutQueryHandler(handle_pre_checkout))
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, handle_successful_payment))

    logger.info("Bot starting (polling mode)...")
    app.run_polling()  # ASSUMPTION: long-polling; switch to run_webhook(...) for production behind HTTPS


if __name__ == "__main__":
    main()
