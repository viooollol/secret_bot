# -*- coding: utf-8 -*-
"""Хранилище данных tuyon (JSON)."""

import json
import os
import logging

from config import (
    DATA_DIR, USERS_FILE, ORDERS_FILE, TICKETS_FILE, TOPUPS_FILE, ORDER_PREFIX,
)

os.makedirs(DATA_DIR, exist_ok=True)

for path, default in [
    (USERS_FILE, {}),
    (ORDERS_FILE, {}),
    (TICKETS_FILE, {}),
    (TOPUPS_FILE, {}),
]:
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(default, f, ensure_ascii=False, indent=2)


def load_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logging.error("Чтение %s: %s", path, e)
        return {}


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_user(uid):
    return load_json(USERS_FILE).get(str(uid))


def set_user(uid, data):
    users = load_json(USERS_FILE)
    users[str(uid)] = data
    save_json(USERS_FILE, users)


def get_orders():
    return load_json(ORDERS_FILE)


def save_orders(orders):
    save_json(ORDERS_FILE, orders)


def get_tickets():
    return load_json(TICKETS_FILE)


def save_tickets(tickets):
    save_json(TICKETS_FILE, tickets)


def get_topups():
    return load_json(TOPUPS_FILE)


def save_topups(topups):
    save_json(TOPUPS_FILE, topups)


def next_order_number():
    orders = get_orders()
    nums = []
    for o in orders.values():
        try:
            nums.append(int(str(o["order_id"]).replace(ORDER_PREFIX, "")))
        except Exception:
            pass
    return f"{ORDER_PREFIX}{max(nums) + 1 if nums else 1}"


def next_ticket_number():
    tickets = get_tickets()
    nums = []
    for t in tickets.values():
        try:
            nums.append(int(str(t["ticket_id"]).replace("T-", "")))
        except Exception:
            pass
    return f"T-{max(nums) + 1 if nums else 1}"
