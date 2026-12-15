# -*- coding: utf-8 -*-
"""Тексты tuyon."""

from config import COUNTRY_PRICES, MANAGER_USERNAME, USD_RATE

NUMBERS_NOTE = (
    "💤 Все номера без владельца (самореги), без спам-блока и без премиума."
)


def usd(rub):
    return rub / USD_RATE


def text_main():
    return (
        "<b>💻 TYUON</b>\n\n"
        "☎️ Виртуальные твинк-номера для Telegram.\n\n"
        "🏴 Страны: +880, +20, +44, +998 и другие.\n\n"
        f"{NUMBERS_NOTE}\n\n"
        f"🚩 Менеджер: {MANAGER_USERNAME}\n\n"
        "💤 Остерегайтесь фейков."
    )


def text_catalog():
    return (
        "<b>💻 Каталог виртуальных номеров</b>\n\n"
        "❔ Выберите страну:\n\n"
        "🏴 Флаг указан около каждой страны."
    )


def text_country(code):
    name, rub, stars = COUNTRY_PRICES[code]
    return (
        f"<b>🏴 {name}</b>\n\n"
        f"💻 Цена:\n\n"
        f"{rub} ₽\n\n"
        f"{stars} ★\n\n"
        f"${usd(rub):.2f} (курс {USD_RATE:.0f} ₽ = 1 $)\n\n"
        f"❔ Оплата: FunPay, Звезды.\n\n"
        f"💤 Комиссия на покупателе.\n\n"
        f"🚩 Менеджер: {MANAGER_USERNAME}"
    )


def text_faq():
    return (
        "<b>❔ FAQ</b>\n\n"
        "☎️ Виртуальные твинк-номера для Telegram.\n\n"
        "🏴 Страны: +880, +20, +44, +998 и другие.\n\n"
        f"{NUMBERS_NOTE} +7 не продаём.\n\n"
        "❔ Нужный номер — уточните наличие у менеджера.\n\n"
        "💻 Оплата: FunPay, Звезды. Комиссия на покупателе.\n\n"
        f"🚩 Менеджер: {MANAGER_USERNAME}\n\n"
        "💤 Остерегайтесь фейков.\n\n"
        "🙋‍♀️ Проблема с заказом — Поддержка, укажите номер заказа."
    )


def text_topup():
    return (
        "<b>💨 Пополнение баланса</b>\n\n"
        "❔ Выберите способ оплаты.\n\n"
        "💤 После оплаты напишите менеджеру, "
        "менеджер зачислит рубли на баланс в боте."
    )
