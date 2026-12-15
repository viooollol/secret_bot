# -*- coding: utf-8 -*-
"""Клавиатуры tuyon."""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from config import ADMIN_ID, COUNTRY_PRICES, STATUS_RU, MANAGER_USERNAME
from storage import get_orders, get_tickets


def kb_main(uid):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("💻 Каталог", callback_data="main_catalog"),
        InlineKeyboardButton("💨 Баланс", callback_data="main_balance"),
        InlineKeyboardButton("🏴 Заказы", callback_data="main_orders"),
        InlineKeyboardButton("❔ FAQ", callback_data="main_faq"),
        InlineKeyboardButton("⚫️ Отзывы", callback_data="main_reviews"),
        InlineKeyboardButton("🙋‍♀️ Поддержка", callback_data="main_support"),
        InlineKeyboardButton("☎️ Менеджер", url=f"https://t.me/{MANAGER_USERNAME.strip('@')}"),
    )
    if uid == ADMIN_ID:
        kb.add(InlineKeyboardButton("⚫️ Админ-панель", callback_data="main_admin"))
    return kb


def kb_admin():
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("💻 Статистика", callback_data="admin_stats"),
        InlineKeyboardButton("🏴 Все заказы", callback_data="admin_orders"),
        InlineKeyboardButton("💨 Начислить", callback_data="admin_give"),
        InlineKeyboardButton("⚫️ Рассылка", callback_data="admin_broadcast"),
        InlineKeyboardButton("🙋‍♀️ Тикеты", callback_data="admin_tickets"),
        InlineKeyboardButton("❔ Пополнения", callback_data="admin_topups"),
        InlineKeyboardButton("💨 Главное меню", callback_data="go_main"),
    )
    return kb


def kb_back(target="go_main"):
    return InlineKeyboardMarkup().add(
        InlineKeyboardButton("💨 Назад", callback_data=target)
    )


def kb_catalog():
    kb = InlineKeyboardMarkup(row_width=2)
    for code, (name, _, _) in COUNTRY_PRICES.items():
        kb.add(InlineKeyboardButton(name, callback_data=f"cat_{code}"))
    kb.add(InlineKeyboardButton("💨 Главное меню", callback_data="go_main"))
    return kb


def kb_country(code):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("💻 Оплатить", callback_data=f"pay_{code}"),
        InlineKeyboardButton("💨 К каталогу", callback_data="go_catalog"),
    )
    return kb


def kb_captcha(options):
    kb = InlineKeyboardMarkup(row_width=2)
    for opt in options:
        kb.add(InlineKeyboardButton(str(opt), callback_data=f"cap_{opt}"))
    kb.add(InlineKeyboardButton("💨 К каталогу", callback_data="go_catalog"))
    return kb


def kb_topup():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("💻 FunPay", callback_data="topup_funpay"),
        InlineKeyboardButton("⚫️ Звезды", callback_data="topup_stars"),
        InlineKeyboardButton("💨 Назад", callback_data="go_main"),
    )
    return kb


def kb_support():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("🙋‍♀️ Новое обращение", callback_data="ticket_new"),
        InlineKeyboardButton("❔ Мои обращения", callback_data="ticket_my"),
        InlineKeyboardButton("💨 Назад", callback_data="go_main"),
    )
    return kb


def kb_ticket_orders(uid):
    orders = get_orders()
    mine = [o for o in orders.values() if o["user_id"] == uid]
    mine = sorted(mine, key=lambda x: x.get("created_at", ""), reverse=True)[:3]
    kb = InlineKeyboardMarkup(row_width=1)
    for o in mine:
        kb.add(InlineKeyboardButton(f"🏴 {o['order_id']}", callback_data=f"tk_{o['order_id']}"))
    kb.add(
        InlineKeyboardButton("☎️ Без заказа", callback_data="tk_none"),
        InlineKeyboardButton("❔ Мои обращения", callback_data="ticket_my"),
        InlineKeyboardButton("💨 Назад", callback_data="go_main"),
    )
    return kb


def kb_ticket_my(uid):
    tickets = get_tickets()
    mine = [t for t in tickets.values() if t["user_id"] == uid]
    mine = sorted(mine, key=lambda x: x.get("created_at", ""), reverse=True)[:10]
    kb = InlineKeyboardMarkup(row_width=2)
    for t in mine:
        kb.add(InlineKeyboardButton(
            f"🙋‍♀️ {t['ticket_id']} — {STATUS_RU.get(t['status'], t['status'])}",
            callback_data=f"tkt_{t['ticket_id']}",
        ))
    kb.add(
        InlineKeyboardButton("🙋‍♀️ Новое обращение", callback_data="ticket_new"),
        InlineKeyboardButton("💨 Назад", callback_data="go_main"),
    )
    return kb


def kb_admin_tickets():
    tickets = get_tickets()
    open_tickets = [t for t in tickets.values() if t["status"] == "open"]
    kb = InlineKeyboardMarkup(row_width=2)
    for t in open_tickets[-10:]:
        kb.add(
            InlineKeyboardButton(f"☎️ Ответить {t['ticket_id']}", callback_data=f"tr_{t['ticket_id']}"),
            InlineKeyboardButton(f"⚫️ Закрыть {t['ticket_id']}", callback_data=f"tc_{t['ticket_id']}"),
        )
    kb.add(InlineKeyboardButton("💨 Назад", callback_data="main_admin"))
    return kb


def kb_order_status(order_id):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("☎️ Выполнен", callback_data=f"os_done_{order_id}"),
        InlineKeyboardButton("⚫️ Отменить", callback_data=f"os_cancel_{order_id}"),
        InlineKeyboardButton("💨 Назад", callback_data="admin_orders"),
    )
    return kb


def kb_credit(uid):
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton(f"💨 Начислить {uid}", callback_data=f"give_prepare_{uid}"))
    return kb
