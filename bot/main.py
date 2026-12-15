# -*- coding: utf-8 -*-
"""
tuyon — виртуальные твинк-номера для Telegram
Точка входа. Вся логика разнесена по модулям.
"""

import os
import logging
import time
import random
import html
from datetime import datetime, timedelta

from aiogram import Bot, Dispatcher, executor, types
from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery,
    InputMediaPhoto, ParseMode
)
from aiogram.dispatcher import FSMContext
from aiogram.contrib.fsm_storage.memory import MemoryStorage

from config import (
    BOT_TOKEN, ADMIN_ID, MANAGER_USERNAME, REVIEWS_CHANNEL,
    SUBSCRIBE_CHANNEL, CHANNEL_ID, LOCAL_PHOTOS,
)
from storage import (
    get_user, set_user, get_orders, save_orders,
    get_tickets, save_tickets, get_topups, save_topups,
    next_order_number, next_ticket_number, load_json, USERS_FILE,
)
from keyboards import (
    kb_main, kb_admin, kb_back, kb_catalog, kb_country, kb_captcha,
    kb_topup, kb_support, kb_ticket_orders, kb_ticket_my, kb_admin_tickets,
    kb_order_status, kb_credit,
)
from texts import (
    text_main, text_catalog, text_country, text_faq, text_topup,
)
from states import BuyStates, SupportStates, AdminStates

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)

ANCHOR_MSG = {}
CARD_MSG = {}


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def photo(slot):
    path = LOCAL_PHOTOS.get(slot)
    if path and os.path.exists(path):
        return types.InputFile(path)
    return None


SUB_CACHE = {}
SUB_CACHE_TTL = 60


async def is_subscribed(user_id):
    stamp = time.time()
    if user_id in SUB_CACHE:
        ts, val = SUB_CACHE[user_id]
        if stamp - ts < SUB_CACHE_TTL:
            return val
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        val = member.status in ("member", "administrator", "creator")
    except Exception as e:
        logging.warning("Подписка %s: %s", user_id, e)
        val = False
    SUB_CACHE[user_id] = (stamp, val)
    return val


def clear_sub_cache(user_id=None):
    if user_id:
        SUB_CACHE.pop(user_id, None)
    else:
        SUB_CACHE.clear()


async def require_sub(callback):
    if await is_subscribed(callback.from_user.id):
        return True
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton(
        "☎️ Подписаться", url=f"https://t.me/{SUBSCRIBE_CHANNEL.strip('@')}"
    ))
    kb.add(InlineKeyboardButton("💨 Проверить", callback_data="check_sub"))
    await render(
        callback.message.chat.id,
        f"⚫️ Доступ только для подписчиков канала {SUBSCRIBE_CHANNEL}.",
        kb,
    )
    await callback.answer()
    return False


def generate_captcha():
    a, b = random.randint(2, 9), random.randint(2, 9)
    op = random.choice(["+", "-"])
    correct = a + b if op == "+" else a - b
    options = {correct}
    while len(options) < 4:
        options.add(correct + random.randint(-3, 3))
    options = list(options)
    random.shuffle(options)
    return f"{a} {op} {b}", correct, options


async def render(chat_id, text, kb=None, image=None):
    """Редактирует карточку. Якорное сообщение не трогает."""
    old = CARD_MSG.get(chat_id)
    kb = kb or InlineKeyboardMarkup()
    if old:
        try:
            if image:
                await bot.edit_message_media(
                    chat_id=chat_id,
                    message_id=old,
                    media=InputMediaPhoto(media=image, caption=text),
                    reply_markup=kb,
                )
            else:
                await bot.edit_message_text(
                    chat_id=chat_id, message_id=old, text=text, reply_markup=kb
                )
            return
        except Exception:
            try:
                await bot.delete_message(chat_id, old)
            except Exception:
                pass
    if image:
        msg = await bot.send_photo(chat_id, image, caption=text, reply_markup=kb)
    else:
        msg = await bot.send_message(chat_id, text, reply_markup=kb)
    CARD_MSG[chat_id] = msg.message_id


async def send_anchor(chat_id, text, kb, image=None):
    """Первое сообщение. Не удаляется при навигации."""
    old = ANCHOR_MSG.get(chat_id)
    if old:
        try:
            if image:
                await bot.edit_message_media(
                    chat_id=chat_id,
                    message_id=old,
                    media=InputMediaPhoto(media=image, caption=text),
                    reply_markup=kb,
                )
            else:
                await bot.edit_message_text(
                    chat_id=chat_id, message_id=old, text=text, reply_markup=kb
                )
            return
        except Exception:
            pass
    if image:
        msg = await bot.send_photo(chat_id, image, caption=text, reply_markup=kb)
    else:
        msg = await bot.send_message(chat_id, text, reply_markup=kb)
    ANCHOR_MSG[chat_id] = msg.message_id


async def replace_command(message):
    try:
        await bot.delete_message(message.chat.id, message.message_id)
    except Exception:
        pass


def admin_only(callback):
    return callback.from_user.id == ADMIN_ID


# ---------- КОМАНДЫ ----------
@dp.message_handler(commands=["start"])
async def cmd_start(message: types.Message):
    uid = message.from_user.id
    if not get_user(uid):
        set_user(uid, {
            "username": message.from_user.username or "",
            "first_name": message.from_user.first_name or "",
            "balance": 0,
            "registered_at": now_str(),
            "last_activity": now_str(),
        })
    await replace_command(message)
    old_card = CARD_MSG.pop(uid, None)
    if old_card:
        try:
            await bot.delete_message(uid, old_card)
        except Exception:
            pass
    if not await is_subscribed(uid):
        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton(
            "☎️ Подписаться", url=f"https://t.me/{SUBSCRIBE_CHANNEL.strip('@')}"
        ))
        kb.add(InlineKeyboardButton("💨 Проверить", callback_data="check_sub"))
        await send_anchor(
            uid,
            f"⚫️ Доступ только для подписчиков канала {SUBSCRIBE_CHANNEL}.",
            kb,
            photo("2"),
        )
        return
    await send_anchor(uid, text_main(), kb_main(uid), photo("2"))


@dp.message_handler(commands=["id"])
async def cmd_id(message: types.Message):
    await replace_command(message)
    await render(
        message.chat.id,
        f"💻 Ваш ID: <code>{message.from_user.id}</code>",
        kb_back(),
    )


@dp.message_handler(commands=["FROGactiv"])
async def cmd_admin(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    await replace_command(message)
    await render(message.chat.id, "<b>⚫️ Админ-панель</b>", kb_admin())


@dp.message_handler(commands=["give"])
async def cmd_give(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    await replace_command(message)
    if len(parts) != 3:
        await render(message.chat.id, "❔ Формат: /give user_id сумма", kb_back())
        return
    try:
        target_id, amount = int(parts[1]), float(parts[2])
    except ValueError:
        await render(message.chat.id, "⚫️ Неверный формат.", kb_back())
        return
    user = get_user(target_id)
    if not user:
        await render(message.chat.id, "⚫️ Пользователь не найден.", kb_back())
        return
    user["balance"] = user.get("balance", 0) + amount
    set_user(target_id, user)
    await render(message.chat.id, f"💨 Начислено {amount} ₽ пользователю {target_id}.", kb_back())
    try:
        await bot.send_message(target_id, f"💨 Начислено {amount} ₽. Баланс: {user['balance']} ₽.")
    except Exception:
        pass


# ---------- ПОПОЛНЕНИЕ ----------
@dp.message_handler(lambda m: m.text and "#пополнение" in m.text.lower())
async def topup_start(message: types.Message):
    if not await is_subscribed(message.from_user.id):
        await replace_command(message)
        await render(
            message.chat.id,
            f"⚫️ Доступ только для подписчиков канала {SUBSCRIBE_CHANNEL}.",
            kb_back(),
        )
        return
    await replace_command(message)
    await render(message.chat.id, text_topup(), kb_topup())


@dp.callback_query_handler(lambda c: c.data in ("topup_funpay", "topup_stars"))
async def topup_method_cb(callback: CallbackQuery):
    if not await require_sub(callback):
        return
    method = "FunPay" if callback.data == "topup_funpay" else "Звезды"
    uid = callback.from_user.id
    topups = get_topups()
    req_id = f"P-{len(topups) + 1}"
    topups[req_id] = {
        "user_id": uid,
        "username": callback.from_user.username or "",
        "method": method,
        "status": "waiting",
        "created_at": now_str(),
    }
    save_topups(topups)
    await render(
        callback.message.chat.id,
        f"💨 Заявка {req_id} создана.\n\n"
        f"💻 Способ: {method}.\n\n"
        f"☎️ Напишите менеджеру {MANAGER_USERNAME}, оплатите и дождитесь зачисления.\n\n"
        f"💤 После зачисления баланс пополнится автоматически.",
        kb_back(),
    )
    await bot.send_message(
        ADMIN_ID,
        f"💨 Заявка на пополнение: {req_id}\n\n"
        f"🙋‍♀️ Пользователь: @{callback.from_user.username or '—'} ({uid})\n\n"
        f"💻 Способ: {method}\n\n"
        f"⚫️ Время: {topups[req_id]['created_at']}",
        reply_markup=kb_credit(uid),
    )
    await callback.answer("Заявка создана")


@dp.callback_query_handler(lambda c: c.data and c.data.startswith("give_prepare_"))
async def give_prepare_cb(callback: CallbackQuery, state: FSMContext):
    if not admin_only(callback):
        await callback.answer("⚫️ Только для админа", show_alert=True)
        return
    uid = int(callback.data.split("_", 2)[2])
    await state.update_data(give_target=uid)
    await AdminStates.give_balance.set()
    await render(
        callback.message.chat.id,
        f"💨 Начисление пользователю {uid}.\n\nВведите сумму в рублях:",
        kb_back("main_admin"),
    )
    await callback.answer()


# ---------- НАВИГАЦИЯ ----------
@dp.callback_query_handler(lambda c: c.data == "check_sub")
async def check_sub_cb(callback: CallbackQuery):
    if await is_subscribed(callback.from_user.id):
        clear_sub_cache(callback.from_user.id)
        await send_anchor(
            callback.message.chat.id,
            text_main(),
            kb_main(callback.from_user.id),
            photo("2"),
        )
    else:
        await callback.answer("⚫️ Вы не подписаны на канал", show_alert=True)


@dp.callback_query_handler(lambda c: c.data in ("go_main", "main_admin"))
async def go_main_cb(callback: CallbackQuery, state: FSMContext):
    await state.finish()
    uid = callback.from_user.id
    if callback.data == "main_admin":
        if uid != ADMIN_ID:
            await callback.answer("⚫️ Только для админа", show_alert=True)
            return
        await render(callback.message.chat.id, "<b>⚫️ Админ-панель</b>", kb_admin())
    else:
        await render(callback.message.chat.id, text_main(), kb_main(uid))
    await callback.answer()


@dp.callback_query_handler(lambda c: c.data == "go_catalog")
async def go_catalog_cb(callback: CallbackQuery, state: FSMContext):
    await state.finish()
    if not await require_sub(callback):
        return
    await render(callback.message.chat.id, text_catalog(), kb_catalog(), photo("1"))
    await callback.answer()


@dp.callback_query_handler(lambda c: c.data == "main_catalog")
async def main_catalog_cb(callback: CallbackQuery):
    if not await require_sub(callback):
        return
    await render(callback.message.chat.id, text_catalog(), kb_catalog(), photo("1"))
    await callback.answer()


@dp.callback_query_handler(lambda c: c.data == "main_balance")
async def main_balance_cb(callback: CallbackQuery):
    if not await require_sub(callback):
        return
    user = get_user(callback.from_user.id)
    bal = user.get("balance", 0) if user else 0
    await render(
        callback.message.chat.id,
        f"<b>💨 Баланс</b>\n\n{bal} ₽\n\n"
        f"❔ Для пополнения напишите боту «#пополнение».",
        kb_back(),
    )
    await callback.answer()


@dp.callback_query_handler(lambda c: c.data == "main_orders")
async def main_orders_cb(callback: CallbackQuery):
    if not await require_sub(callback):
        return
    from config import STATUS_RU
    orders = get_orders()
    mine = [o for o in orders.values() if o["user_id"] == callback.from_user.id]
    if not mine:
        text = "🏴 Заказов нет."
    else:
        text = "<b>🏴 Ваши заказы</b>\n\n"
        for o in mine[-5:]:
            text += (
                f"🏴 {o['order_id']} | {o.get('country_name', '')}\n\n"
                f"{o.get('price', 0)} ₽ | {STATUS_RU.get(o['status'], o['status'])}\n\n"
                f"{o['created_at']}\n\n"
            )
    await render(callback.message.chat.id, text, kb_back())
    await callback.answer()


@dp.callback_query_handler(lambda c: c.data == "main_faq")
async def main_faq_cb(callback: CallbackQuery):
    if not await require_sub(callback):
        return
    await render(callback.message.chat.id, text_faq(), kb_back())
    await callback.answer()


@dp.callback_query_handler(lambda c: c.data == "main_reviews")
async def main_reviews_cb(callback: CallbackQuery):
    if not await require_sub(callback):
        return
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton(
        "⚫️ Канал отзывов", url=f"https://t.me/{REVIEWS_CHANNEL.strip('@')}"
    ))
    kb.add(InlineKeyboardButton("💨 Назад", callback_data="go_main"))
    await render(callback.message.chat.id, "<b>⚫️ Отзывы</b>", kb)
    await callback.answer()


# ---------- ПОКУПКА ----------
@dp.callback_query_handler(lambda c: c.data and c.data.startswith("cat_"))
async def cat_cb(callback: CallbackQuery):
    if not await require_sub(callback):
        return
    code = callback.data.split("_", 1)[1]
    from config import COUNTRY_PRICES
    if code not in COUNTRY_PRICES:
        await callback.answer("⚫️ Неверный выбор")
        return
    await render(callback.message.chat.id, text_country(code), kb_country(code))
    await callback.answer()


@dp.callback_query_handler(lambda c: c.data and c.data.startswith("pay_"))
async def pay_cb(callback: CallbackQuery, state: FSMContext):
    if not await require_sub(callback):
        return
    code = callback.data.split("_", 1)[1]
    from config import COUNTRY_PRICES
    if code not in COUNTRY_PRICES:
        await callback.answer("⚫️ Неверный выбор")
        return
    question, correct, options = generate_captcha()
    await state.update_data(country_code=code, captcha_correct=correct)
    await BuyStates.captcha.set()
    await render(
        callback.message.chat.id,
        f"<b>❔ Подтверждение</b>\n\nВыберите ответ: {question}",
        kb_captcha(options),
    )
    await callback.answer()


@dp.callback_query_handler(lambda c: c.data and c.data.startswith("cap_"), state=BuyStates.captcha)
async def captcha_cb(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    try:
        chosen = int(callback.data.split("_", 1)[1])
    except ValueError:
        await callback.answer("⚫️ Ошибка")
        return
    if chosen != data.get("captcha_correct"):
        question, correct, options = generate_captcha()
        await state.update_data(captcha_correct=correct)
        await render(
            callback.message.chat.id,
            f"⚫️ Неверно. Ещё раз.\n\nВыберите ответ: {question}",
            kb_captcha(options),
        )
        await callback.answer("⚫️ Неверно")
        return
    uid = callback.from_user.id
    user = get_user(uid)
    code = data.get("country_code")
    from config import COUNTRY_PRICES
    name, rub, stars = COUNTRY_PRICES.get(code, ("", 0, 0))
    if not user or user.get("balance", 0) < rub:
        await state.finish()
        await render(
            callback.message.chat.id,
            f"⚫️ Недостаточно средств. Нужно {rub} ₽.\n\n"
            f"❔ Напишите боту «#пополнение».",
            kb_back("go_catalog"),
        )
        await callback.answer()
        return
    order_id = next_order_number()
    user["balance"] -= rub
    set_user(uid, user)
    orders = get_orders()
    created = now_str()
    orders[order_id] = {
        "order_id": order_id,
        "user_id": uid,
        "username": callback.from_user.username or "",
        "country": code,
        "country_name": name,
        "price": rub,
        "stars": stars,
        "status": "pending",
        "created_at": created,
    }
    save_orders(orders)
    await state.finish()
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton(
        f"☎️ Написать {MANAGER_USERNAME} за кодом",
        url=f"https://t.me/{MANAGER_USERNAME.strip('@')}",
    ))
    kb.add(InlineKeyboardButton("💨 Главное меню", callback_data="go_main"))
    await render(
        callback.message.chat.id,
        f"<b>💻 Оплачено</b>\n\n"
        f"🏴 Заказ: {order_id}\n\n"
        f"💻 Товар: {name}\n\n"
        f"💨 Списано: {rub} ₽\n\n"
        f"🚩 Напишите менеджеру {MANAGER_USERNAME} за кодом или дождитесь ответа.",
        kb,
    )
    await bot.send_message(
        ADMIN_ID,
        f"🏴 Новый заказ: {order_id}\n\n"
        f"⚫️ Время: {created}\n\n"
        f"🙋‍♀️ Пользователь: @{callback.from_user.username or '—'} ({uid})\n\n"
        f"💻 Товар: {name} | {rub} ₽ / {stars} ★\n\n"
        f"💨 Баланс: {user['balance']} ₽",
    )
    await callback.answer("💻 Оплачено")


# ---------- ПОДДЕРЖКА ----------
@dp.callback_query_handler(lambda c: c.data == "main_support")
async def main_support_cb(callback: CallbackQuery):
    if not await require_sub(callback):
        return
    await render(callback.message.chat.id, "<b>🙋‍♀️ Поддержка</b>", kb_support())
    await callback.answer()


@dp.callback_query_handler(lambda c: c.data == "ticket_new")
async def ticket_new_cb(callback: CallbackQuery):
    if not await require_sub(callback):
        return
    await render(
        callback.message.chat.id,
        "<b>🙋‍♀️ Поддержка</b>\n\n❔ Выберите заказ:",
        kb_ticket_orders(callback.from_user.id),
    )
    await callback.answer()


@dp.callback_query_handler(lambda c: c.data == "ticket_my")
async def ticket_my_cb(callback: CallbackQuery):
    if not await require_sub(callback):
        return
    from config import STATUS_RU
    tickets = get_tickets()
    mine = [t for t in tickets.values() if t["user_id"] == callback.from_user.id]
    if not mine:
        text = "🙋‍♀️ Обращений нет."
    else:
        text = "<b>🙋‍♀️ Мои обращения</b>\n\n"
        for t in sorted(mine, key=lambda x: x.get("created_at", ""), reverse=True)[:10]:
            text += (
                f"🙋‍♀️ {t['ticket_id']} | {STATUS_RU.get(t['status'], t['status'])} | {t['created_at']}\n\n"
                f"{html.escape(t['text'][:80])}\n\n"
            )
    await render(callback.message.chat.id, text, kb_ticket_my(callback.from_user.id))
    await callback.answer()


@dp.callback_query_handler(lambda c: c.data and c.data.startswith("tkt_"))
async def tkt_open_cb(callback: CallbackQuery):
    if not await require_sub(callback):
        return
    from config import STATUS_RU
    ticket_id = callback.data.split("_", 1)[1]
    t = get_tickets().get(ticket_id)
    if not t or t["user_id"] != callback.from_user.id:
        await callback.answer("⚫️ Обращение не найдено")
        return
    text = (
        f"<b>🙋‍♀️ Обращение {t['ticket_id']}</b>\n\n"
        f"❔ Статус: {STATUS_RU.get(t['status'], t['status'])}\n\n"
        f"⚫️ Создано: {t['created_at']}\n\n"
    )
    if t.get("order_id"):
        text += f"🏴 Заказ: {t['order_id']}\n\n"
    text += f"☎️ Ваш текст:\n\n{html.escape(t['text'])}\n\n"
    if t.get("admin_reply"):
        text += (
            f"💻 Ответ администратора:\n\n{html.escape(t['admin_reply'])}\n\n"
            f"{t.get('replied_at', '')}"
        )
    await render(callback.message.chat.id, text, kb_back("ticket_my"))
    await callback.answer()


@dp.callback_query_handler(lambda c: c.data and c.data.startswith("tk_"))
async def tk_select_cb(callback: CallbackQuery, state: FSMContext):
    order_id = callback.data.split("_", 1)[1]
    if order_id == "none":
        order_id = None
    await state.update_data(ticket_order=order_id)
    await SupportStates.writing_ticket.set()
    await render(callback.message.chat.id, "☎️ Опишите проблему одним сообщением.", kb_back())
    await callback.answer()


@dp.message_handler(state=SupportStates.writing_ticket)
async def ticket_text(message: types.Message, state: FSMContext):
    if not message.text:
        return
    order_id = (await state.get_data()).get("ticket_order")
    tickets = get_tickets()
    ticket_id = next_ticket_number()
    tickets[ticket_id] = {
        "ticket_id": ticket_id,
        "user_id": message.from_user.id,
        "username": message.from_user.username or "",
        "order_id": order_id,
        "text": message.text,
        "status": "open",
        "created_at": now_str(),
        "admin_reply": "",
        "replied_at": "",
    }
    save_tickets(tickets)
    await state.finish()
    await replace_command(message)
    order_str = f" | заказ {order_id}" if order_id else ""
    await render(message.chat.id, f"🙋‍♀️ Тикет {ticket_id}{order_str} создан.", kb_back())
    await bot.send_message(
        ADMIN_ID,
        f"🙋‍♀️ Тикет {ticket_id}{order_str}\n\n"
        f"☎️ Пользователь: @{message.from_user.username or '—'} ({message.from_user.id})\n\n"
        f"💻 Текст: {html.escape(message.text)}",
    )


# ---------- АДМИН ----------
@dp.callback_query_handler(lambda c: c.data == "admin_stats")
async def admin_stats_cb(callback: CallbackQuery):
    if not admin_only(callback):
        await callback.answer("⚫️ Только для админа", show_alert=True)
        return
    users, orders = load_json(USERS_FILE), get_orders()
    now = datetime.now()
    day, week = now - timedelta(hours=24), now - timedelta(days=7)
    new24 = 0
    for u in users.values():
        try:
            if datetime.strptime(u.get("registered_at", "2000-01-01"), "%Y-%m-%d %H:%M:%S") > day:
                new24 += 1
        except Exception:
            pass
    ord24 = ord7 = 0
    for o in orders.values():
        try:
            created = datetime.strptime(o.get("created_at", "2000-01-01"), "%Y-%m-%d %H:%M:%S")
            if created > day:
                ord24 += 1
            if created > week:
                ord7 += 1
        except Exception:
            pass
    await render(
        callback.message.chat.id,
        f"<b>💻 Статистика</b>\n\n"
        f"🙋‍♀️ Пользователей: {len(users)}\n\n"
        f"🏴 Новых за 24 ч: {new24}\n\n"
        f"💻 Заказов за 24 ч: {ord24}\n\n"
        f"⚫️ Заказов за 7 дней: {ord7}",
        kb_admin(),
    )
    await callback.answer()


@dp.callback_query_handler(lambda c: c.data == "admin_orders")
async def admin_orders_cb(callback: CallbackQuery):
    if not admin_only(callback):
        await callback.answer("⚫️ Только для админа", show_alert=True)
        return
    orders = get_orders()
    pending = [o for o in orders.values() if o["status"] == "pending"]
    if not pending:
        await render(callback.message.chat.id, "🏴 Заказов в ожидании нет.", kb_admin())
    else:
        text = "<b>🏴 Заказы в ожидании</b>\n\n"
        kb = InlineKeyboardMarkup(row_width=1)
        for o in pending[-10:]:
            text += (
                f"🏴 {o['order_id']} | @{o.get('username', '—')} ({o['user_id']})\n\n"
                f"💻 {o.get('country_name', '')} | {o.get('price', 0)} ₽\n\n"
                f"⚫️ {o['created_at']}\n\n"
            )
            kb.add(InlineKeyboardButton(
                f"☎️ {o['order_id']}", callback_data=f"os_view_{o['order_id']}"
            ))
        kb.add(InlineKeyboardButton("💨 Назад", callback_data="main_admin"))
        await render(callback.message.chat.id, text, kb)
    await callback.answer()


@dp.callback_query_handler(lambda c: c.data and c.data.startswith("os_view_"))
async def os_view_cb(callback: CallbackQuery):
    if not admin_only(callback):
        await callback.answer("⚫️ Только для админа", show_alert=True)
        return
    from config import STATUS_RU
    order_id = callback.data.split("_", 2)[2]
    o = get_orders().get(order_id)
    if not o:
        await callback.answer("⚫️ Заказ не найден")
        return
    await render(
        callback.message.chat.id,
        f"<b>🏴 Заказ {o['order_id']}</b>\n\n"
        f"🙋‍♀️ Пользователь: @{o.get('username', '—')} ({o['user_id']})\n\n"
        f"💻 Товар: {o.get('country_name', '')} | {o.get('price', 0)} ₽\n\n"
        f"❔ Статус: {STATUS_RU.get(o['status'], o['status'])}\n\n"
        f"⚫️ Дата: {o['created_at']}",
        kb_order_status(order_id),
    )
    await callback.answer()


@dp.callback_query_handler(
    lambda c: c.data and (c.data.startswith("os_done_") or c.data.startswith("os_cancel_"))
)
async def os_set_cb(callback: CallbackQuery):
    if not admin_only(callback):
        await callback.answer("⚫️ Только для админа", show_alert=True)
        return
    from config import STATUS_RU
    action, _, order_id = callback.data.split("_", 2)
    orders = get_orders()
    if order_id not in orders:
        await callback.answer("⚫️ Заказ не найден")
        return
    status = "done" if action == "done" else "cancelled"
    orders[order_id]["status"] = status
    save_orders(orders)
    try:
        await bot.send_message(
            orders[order_id]["user_id"],
            f"🏴 Заказ {order_id}: {STATUS_RU[status]}.",
        )
    except Exception:
        pass
    await callback.answer("💨 Статус обновлён")
    await render(
        callback.message.chat.id,
        f"<b>🏴 Заказ {order_id}</b>\n\n❔ Статус: {STATUS_RU[status]}",
        kb_order_status(order_id),
    )


@dp.callback_query_handler(lambda c: c.data == "admin_give")
async def admin_give_cb(callback: CallbackQuery, state: FSMContext):
    if not admin_only(callback):
        await callback.answer("⚫️ Только для админа", show_alert=True)
        return
    await AdminStates.give_balance.set()
    await render(
        callback.message.chat.id,
        "💨 Формат: user_id сумма\n\nПример: 123456789 100",
        kb_admin(),
    )
    await callback.answer()


@dp.message_handler(state=AdminStates.give_balance)
async def admin_give_text(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await state.finish()
        return
    pre = (await state.get_data()).get("give_target")
    parts = message.text.split() if message.text else []
    await replace_command(message)
    try:
        if pre and len(parts) == 1:
            target_id, amount = pre, float(parts[0])
        elif len(parts) == 2:
            target_id, amount = int(parts[0]), float(parts[1])
        else:
            raise ValueError
    except ValueError:
        await state.finish()
        await render(message.chat.id, "⚫️ Формат: user_id сумма", kb_admin())
        return
    user = get_user(target_id)
    if not user:
        await state.finish()
        await render(message.chat.id, "⚫️ Пользователь не найден.", kb_admin())
        return
    user["balance"] = user.get("balance", 0) + amount
    set_user(target_id, user)
    await state.finish()
    await render(message.chat.id, f"💨 Начислено {amount} ₽ пользователю {target_id}.", kb_admin())
    try:
        await bot.send_message(target_id, f"💨 Начислено {amount} ₽. Баланс: {user['balance']} ₽.")
    except Exception:
        pass


@dp.callback_query_handler(lambda c: c.data == "admin_broadcast")
async def admin_broadcast_cb(callback: CallbackQuery, state: FSMContext):
    if not admin_only(callback):
        await callback.answer("⚫️ Только для админа", show_alert=True)
        return
    await AdminStates.broadcast.set()
    await render(callback.message.chat.id, "⚫️ Введите текст рассылки.", kb_admin())
    await callback.answer()


@dp.message_handler(state=AdminStates.broadcast)
async def admin_broadcast_text(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await state.finish()
        return
    users = load_json(USERS_FILE)
    count = 0
    for uid in users:
        try:
            await bot.send_message(int(uid), f"⚫️ Рассылка:\n\n{message.text}")
            count += 1
        except Exception:
            pass
    await state.finish()
    await replace_command(message)
    await render(message.chat.id, f"💨 Отправлено пользователям: {count}.", kb_admin())


@dp.callback_query_handler(lambda c: c.data == "admin_topups")
async def admin_topups_cb(callback: CallbackQuery):
    if not admin_only(callback):
        await callback.answer("⚫️ Только для админа", show_alert=True)
        return
    topups = get_topups()
    waiting = [t for t in topups.values() if t["status"] == "waiting"]
    if not waiting:
        await render(callback.message.chat.id, "💨 Заявок на пополнение нет.", kb_admin())
    else:
        text = "<b>💨 Заявки на пополнение</b>\n\n"
        kb = InlineKeyboardMarkup(row_width=1)
        for req_id, t in list(topups.items())[-10:]:
            if t["status"] != "waiting":
                continue
            text += (
                f"💻 Заявка {req_id}\n\n"
                f"🙋‍♀️ @{t.get('username', '—')} ({t['user_id']})\n\n"
                f"⚫️ Способ: {t['method']}\n\n"
                f"💤 {t['created_at']}\n\n"
            )
            kb.add(InlineKeyboardButton(
                f"💨 Начислить {t['user_id']}",
                callback_data=f"give_prepare_{t['user_id']}",
            ))
        kb.add(InlineKeyboardButton("💨 Назад", callback_data="main_admin"))
        await render(callback.message.chat.id, text, kb)
    await callback.answer()


@dp.callback_query_handler(lambda c: c.data == "admin_tickets")
async def admin_tickets_cb(callback: CallbackQuery):
    if not admin_only(callback):
        await callback.answer("⚫️ Только для админа", show_alert=True)
        return
    tickets = get_tickets()
    open_tickets = [t for t in tickets.values() if t["status"] == "open"]
    if not open_tickets:
        await render(callback.message.chat.id, "🙋‍♀️ Открытых тикетов нет.", kb_admin())
    else:
        text = "<b>🙋‍♀️ Открытые тикеты</b>\n\n"
        for t in open_tickets[-10:]:
            order_str = f" | заказ {t.get('order_id')}" if t.get("order_id") else ""
            text += (
                f"🙋‍♀️ {t['ticket_id']} | @{t.get('username', '—')} ({t['user_id']}){order_str}\n\n"
                f"☎️ {html.escape(t['text'][:80])}\n\n"
                f"💤 {t['created_at']}\n\n"
            )
        await render(callback.message.chat.id, text, kb_admin_tickets())
    await callback.answer()


@dp.callback_query_handler(lambda c: c.data and c.data.startswith("tr_"))
async def admin_ticket_reply_cb(callback: CallbackQuery, state: FSMContext):
    if not admin_only(callback):
        await callback.answer("⚫️ Только для админа", show_alert=True)
        return
    ticket_id = callback.data.split("_", 1)[1]
    t = get_tickets().get(ticket_id)
    if not t:
        await callback.answer("⚫️ Тикет не найден")
        return
    await state.update_data(reply_ticket=ticket_id)
    await AdminStates.reply_ticket.set()
    await render(
        callback.message.chat.id,
        f"<b>☎️ Ответ по тикету {ticket_id}</b>\n\n"
        f"{html.escape(t['text'])}\n\n"
        f"❔ Введите ответ:",
        kb_back("admin_tickets"),
    )
    await callback.answer()


@dp.message_handler(state=AdminStates.reply_ticket)
async def admin_ticket_reply_text(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID or not message.text:
        return
    ticket_id = (await state.get_data()).get("reply_ticket")
    tickets = get_tickets()
    t = tickets.get(ticket_id)
    if not t:
        await state.finish()
        await render(message.chat.id, "⚫️ Тикет не найден.", kb_admin())
        return
    t["status"] = "answered"
    t["admin_reply"] = message.text
    t["replied_at"] = now_str()
    save_tickets(tickets)
    await state.finish()
    await replace_command(message)
    await render(message.chat.id, f"💻 Ответ по тикету {ticket_id} отправлен.", kb_admin())
    try:
        await bot.send_message(
            t["user_id"],
            f"☎️ Ответ по вашему обращению {ticket_id}:\n\n{html.escape(message.text)}",
        )
    except Exception:
        pass


@dp.callback_query_handler(lambda c: c.data and c.data.startswith("tc_"))
async def admin_ticket_close_cb(callback: CallbackQuery):
    if not admin_only(callback):
        await callback.answer("⚫️ Только для админа", show_alert=True)
        return
    ticket_id = callback.data.split("_", 1)[1]
    tickets = get_tickets()
    t = tickets.get(ticket_id)
    if not t:
        await callback.answer("⚫️ Тикет не найден")
        return
    t["status"] = "closed"
    save_tickets(tickets)
    try:
        await bot.send_message(t["user_id"], f"🙋‍♀️ Обращение {ticket_id} закрыто.")
    except Exception:
        pass
    remaining = [x for x in tickets.values() if x["status"] == "open"]
    await callback.answer("💨 Тикет закрыт")
    if remaining:
        text = "<b>🙋‍♀️ Открытые тикеты</b>\n\n"
        for x in remaining[-10:]:
            order_str = f" | заказ {x.get('order_id')}" if x.get("order_id") else ""
            text += (
                f"🙋‍♀️ {x['ticket_id']} | @{x.get('username', '—')}{order_str}\n\n"
                f"☎️ {html.escape(x['text'][:80])}\n\n"
            )
        await render(callback.message.chat.id, text, kb_admin_tickets())
    else:
        await render(callback.message.chat.id, "🙋‍♀️ Открытых тикетов нет.", kb_admin())


@dp.message_handler()
async def echo(message: types.Message):
    await replace_command(message)


if __name__ == "__main__":
    executor.start_polling(dp, skip_updates=True)
