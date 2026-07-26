"""
i18n.py -- all user-facing text for the sales bot, in one place.

ASSUMPTION: translations below are functional machine/best-effort
translations, not reviewed by a native speaker of each language. They're
good enough to run and test the bot end-to-end, but get a native speaker
to proofread zh/ru/ar strings before a real launch -- wrong tone or a
mistranslated button label is an easy thing to miss otherwise.

Each language entry has a display "flag" + "name" (used on the language
picker) and a "strings" dict of every piece of text the bot sends.
Add a new language by copying one block and translating "strings".
"""

LANGUAGES = {
    "en": {
        "flag": "🇺🇸",
        "name": "English",
        "strings": {
            "choose_language": "Please choose your language:",
            "welcome": "Welcome! Browse our T-shirt collection below.",
            "catalog_title": "🛍 Our T-Shirts:",
            "label_price": "Price",
            "label_in_stock": "In stock",
            "label_out_of_stock": "Out of stock",
            "btn_add_to_cart": "➕ Add to Cart",
            "btn_buy_now": "⚡ Buy Now",
            "btn_back_to_catalog": "⬅️ Back to catalog",
            "btn_browse_catalog": "🛍 Browse catalog",
            "added_to_cart": "Added *{name}* to your cart.",
            "only_n_left": "Sorry, only {n} left in stock -- adjusted your quantity.",
            "item_out_of_stock": "Sorry, *{name}* just sold out.",
            "cart_title": "🧺 *Your cart:*",
            "cart_empty": "Your cart is empty.",
            "label_total": "Total",
            "btn_checkout": "✅ Checkout",
            "btn_clear_cart": "🗑 Clear cart",
            "choose_payment_method": "How would you like to pay?",
            "btn_pay_card": "💳 Pay by Card",
            "btn_cod": "💵 Cash on Delivery",
            "cart_empty_checkout": "Your cart is empty -- add something from the catalog first.",
            "order_placed_cod": "✅ Order placed! Order #{order_id}, total {total}. "
                                 "We'll contact you to arrange delivery and collect payment.",
            "payment_received": "✅ Payment received -- thank you! Order #{order_id}, total {total}.",
            "cancel_done": "Cancelled. Your cart has been cleared.",
            "nothing_to_cancel": "There's nothing to cancel -- your cart is already empty.",
            "help_text": "Commands:\n"
                          "/catalog -- browse T-shirts\n"
                          "/cart -- view your cart\n"
                          "/checkout -- pay for your cart\n"
                          "/cancel -- clear your cart / cancel the current order\n"
                          "/language -- change language\n"
                          "/help -- show this message",
        },
    },
    "zh": {
        "flag": "🇨🇳",
        "name": "中文",
        "strings": {
            "choose_language": "请选择您的语言：",
            "welcome": "欢迎！请浏览我们的T恤系列。",
            "catalog_title": "🛍 我们的T恤：",
            "label_price": "价格",
            "label_in_stock": "库存",
            "label_out_of_stock": "缺货",
            "btn_add_to_cart": "➕ 加入购物车",
            "btn_buy_now": "⚡ 立即购买",
            "btn_back_to_catalog": "⬅️ 返回商品列表",
            "btn_browse_catalog": "🛍 浏览商品",
            "added_to_cart": "已将 *{name}* 加入购物车。",
            "only_n_left": "抱歉，仅剩 {n} 件 -- 已为您调整数量。",
            "item_out_of_stock": "抱歉，*{name}* 刚刚售罄。",
            "cart_title": "🧺 *您的购物车：*",
            "cart_empty": "您的购物车是空的。",
            "label_total": "总计",
            "btn_checkout": "✅ 结算",
            "btn_clear_cart": "🗑 清空购物车",
            "choose_payment_method": "请选择支付方式：",
            "btn_pay_card": "💳 银行卡支付",
            "btn_cod": "💵 货到付款",
            "cart_empty_checkout": "您的购物车是空的 -- 请先从商品列表中添加商品。",
            "order_placed_cod": "✅ 订单已提交！订单号 #{order_id}，总计 {total}。"
                                 "我们会与您联系安排送货和收款。",
            "payment_received": "✅ 已收到付款，谢谢！订单号 #{order_id}，总计 {total}。",
            "cancel_done": "已取消，您的购物车已清空。",
            "nothing_to_cancel": "没有可取消的内容 -- 您的购物车已经是空的。",
            "help_text": "命令列表：\n"
                          "/catalog -- 浏览T恤\n"
                          "/cart -- 查看购物车\n"
                          "/checkout -- 结算购物车\n"
                          "/cancel -- 清空购物车 / 取消当前订单\n"
                          "/language -- 更改语言\n"
                          "/help -- 显示此消息",
        },
    },
    "ru": {
        "flag": "🇷🇺",
        "name": "Русский",
        "strings": {
            "choose_language": "Пожалуйста, выберите язык:",
            "welcome": "Добро пожаловать! Посмотрите нашу коллекцию футболок ниже.",
            "catalog_title": "🛍 Наши футболки:",
            "label_price": "Цена",
            "label_in_stock": "В наличии",
            "label_out_of_stock": "Нет в наличии",
            "btn_add_to_cart": "➕ Добавить в корзину",
            "btn_buy_now": "⚡ Купить сейчас",
            "btn_back_to_catalog": "⬅️ Назад к каталогу",
            "btn_browse_catalog": "🛍 Смотреть каталог",
            "added_to_cart": "*{name}* добавлен в корзину.",
            "only_n_left": "Извините, осталось только {n} шт. -- количество скорректировано.",
            "item_out_of_stock": "Извините, *{name}* только что распродан.",
            "cart_title": "🧺 *Ваша корзина:*",
            "cart_empty": "Ваша корзина пуста.",
            "label_total": "Итого",
            "btn_checkout": "✅ Оформить заказ",
            "btn_clear_cart": "🗑 Очистить корзину",
            "choose_payment_method": "Как вы хотите оплатить?",
            "btn_pay_card": "💳 Оплата картой",
            "btn_cod": "💵 Оплата при доставке",
            "cart_empty_checkout": "Ваша корзина пуста -- сначала добавьте товар из каталога.",
            "order_placed_cod": "✅ Заказ оформлен! Заказ #{order_id}, сумма {total}. "
                                 "Мы свяжемся с вами для доставки и оплаты.",
            "payment_received": "✅ Оплата получена, спасибо! Заказ #{order_id}, сумма {total}.",
            "cancel_done": "Отменено. Ваша корзина очищена.",
            "nothing_to_cancel": "Нечего отменять -- ваша корзина уже пуста.",
            "help_text": "Команды:\n"
                          "/catalog -- посмотреть футболки\n"
                          "/cart -- посмотреть корзину\n"
                          "/checkout -- оплатить корзину\n"
                          "/cancel -- очистить корзину / отменить заказ\n"
                          "/language -- сменить язык\n"
                          "/help -- показать это сообщение",
        },
    },
    "ar": {
        "flag": "🇸🇦",
        "name": "العربية",
        "strings": {
            "choose_language": "يرجى اختيار لغتك:",
            "welcome": "أهلاً بك! تصفح مجموعة القمصان لدينا أدناه.",
            "catalog_title": "🛍 قمصاننا:",
            "label_price": "السعر",
            "label_in_stock": "المتوفر",
            "label_out_of_stock": "غير متوفر",
            "btn_add_to_cart": "➕ أضف إلى السلة",
            "btn_buy_now": "⚡ اشترِ الآن",
            "btn_back_to_catalog": "⬅️ العودة إلى القائمة",
            "btn_browse_catalog": "🛍 تصفح المنتجات",
            "added_to_cart": "تمت إضافة *{name}* إلى سلتك.",
            "only_n_left": "عذراً، تبقى {n} فقط -- تم تعديل الكمية.",
            "item_out_of_stock": "عذراً، *{name}* نفدت للتو.",
            "cart_title": "🧺 *سلتك:*",
            "cart_empty": "سلتك فارغة.",
            "label_total": "الإجمالي",
            "btn_checkout": "✅ إتمام الشراء",
            "btn_clear_cart": "🗑 إفراغ السلة",
            "choose_payment_method": "كيف تود الدفع؟",
            "btn_pay_card": "💳 الدفع بالبطاقة",
            "btn_cod": "💵 الدفع عند الاستلام",
            "cart_empty_checkout": "سلتك فارغة -- الرجاء إضافة منتج من القائمة أولاً.",
            "order_placed_cod": "✅ تم تقديم الطلب! رقم الطلب #{order_id}، الإجمالي {total}. "
                                 "سنتواصل معك لترتيب التوصيل والدفع.",
            "payment_received": "✅ تم استلام الدفع، شكراً لك! رقم الطلب #{order_id}، الإجمالي {total}.",
            "cancel_done": "تم الإلغاء. تم إفراغ سلتك.",
            "nothing_to_cancel": "لا يوجد ما يمكن إلغاؤه -- سلتك فارغة بالفعل.",
            "help_text": "الأوامر:\n"
                          "/catalog -- تصفح القمصان\n"
                          "/cart -- عرض السلة\n"
                          "/checkout -- الدفع\n"
                          "/cancel -- إفراغ السلة / إلغاء الطلب الحالي\n"
                          "/language -- تغيير اللغة\n"
                          "/help -- عرض هذه الرسالة",
        },
    },
}

DEFAULT_LANGUAGE = "en"


def t(lang_code: str, key: str, **kwargs) -> str:
    """Look up a translated string and .format() it with kwargs."""
    lang = LANGUAGES.get(lang_code, LANGUAGES[DEFAULT_LANGUAGE])
    text = lang["strings"].get(key) or LANGUAGES[DEFAULT_LANGUAGE]["strings"][key]
    return text.format(**kwargs) if kwargs else text
