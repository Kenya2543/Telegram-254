# Telegram T-Shirt Sales Bot

Multi-language catalog + cart + checkout (card via Stripe, or Cash on
Delivery), with an order alert sent straight to you.

## What it does

- `/start` -> customer picks a language: 🇺🇸 English, 🇨🇳 Chinese,
  🇷🇺 Russian, 🇸🇦 Arabic
- Catalog of 7 T-shirts, each showing price (USD) and units in stock
- Add to Cart, or Buy Now for a one-tap shortcut into checkout
- Checkout asks the payment method: 💳 Card (Stripe, native Telegram
  payment sheet) or 💵 Cash on Delivery (order logged, no money
  collected by the bot)
- The moment an order is placed (paid or COD), **you** get a Telegram
  message with the buyer, items, total, and payment method
- Bot command menu (the "/" button in Telegram) includes `/cancel` to
  clear the cart / bail out of an order, plus `/catalog`, `/cart`,
  `/checkout`, `/language`, `/help`

## Setup

1. **Create the bot**
   Message [@BotFather](https://t.me/BotFather) → `/newbot` → copy the
   token.

2. **Connect Stripe as the payment provider**
   @BotFather → `/mybots` → your bot → **Payments** → **Stripe** →
   connect your account → copy the provider token. Use the **test**
   token first.

3. **Get your own chat id (for order alerts)**
   Message [@userinfobot](https://t.me/userinfobot) (or any similar
   "what's my id" bot) and copy the numeric id. Then message your own
   new bot once with any text — Telegram only lets a bot message a user
   who has messaged it first.

4. **Configure**
   ```
   cp .env.example .env
   ```
   Fill in `BOT_TOKEN`, `PAYMENT_PROVIDER_TOKEN`, and `ADMIN_CHAT_ID`.

5. **Install & run**
   ```
   pip install -r requirements.txt
   python3 main.py
   ```
   Keep the process running (systemd/pm2/container) on whatever server
   you deploy to.

6. **Test it**
   In Telegram: `/start` → pick a language → tap a T-shirt → Add to
   Cart → `/cart` → Checkout → try both payment methods. For the card
   path with a Stripe *test* token, use
   [Stripe's test card numbers](https://stripe.com/docs/testing)
   (e.g. `4242 4242 4242 4242`, any future expiry, any CVC). You should
   see the order-alert message land in your own chat with the bot's
   admin account within a second or two either way.

## Editing the catalog

Products are seeded into SQLite from `PRODUCTS_SEED` in `main.py` on
first run only (so re-starting the bot doesn't reset stock you've
already sold). To change the starting catalog, edit `PRODUCTS_SEED`
and delete `salesbot.db` before the next run. For ongoing price/stock
edits after launch, update rows directly in the `products` table (a
tiny admin command to do this in-chat is a natural next addition —
see below).

## Editing translations

All user-facing text lives in `i18n.py`, one dict per language. The
zh/ru/ar strings are functional but not reviewed by a native speaker —
get someone fluent to proofread before a real launch.

## What's included / what's not

Included: 4-language UI, 7-product catalog with live stock, cart,
two payment methods, seller order alerts, `/cancel` and a localized
command menu.

Not included (each spot to extend is marked `ASSUMPTION:` in the
code): multi-currency pricing, shipping address / delivery cost
calculation, an in-chat admin panel for editing products, per-user
order history (`/myorders`), stock reservation locking for very high
concurrency, size/color variants per T-shirt.

## Files

- `main.py` — the bot
- `i18n.py` — all translated text, one file, easy to hand to a translator
- `requirements.txt` — dependencies
- `.env.example` — config template (copy to `.env`)
- `salesbot.db` — created automatically on first run (SQLite: users,
  products, cart, orders)
