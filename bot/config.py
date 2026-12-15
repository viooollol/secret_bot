# -*- coding: utf-8 -*-
"""Конфигурация tuyon."""

import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "5255430607"))
MANAGER_USERNAME = os.getenv("MANAGER_USERNAME", "@tyuon_tg")
REVIEWS_CHANNEL = os.getenv("REVIEWS_CHANNEL", "@tyuon_revievs")
SUBSCRIBE_CHANNEL = os.getenv("SUBSCRIBE_CHANNEL", "@tyuon1")
CHANNEL_ID = int(os.getenv("CHANNEL_ID", "-1005675796962"))
ORDER_PREFIX = os.getenv("ORDER_PREFIX", "TUYON-")
USD_RATE = float(os.getenv("USD_RATE", "90"))

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не задан")

DATA_DIR = "data"
USERS_FILE = os.path.join(DATA_DIR, "users.json")
ORDERS_FILE = os.path.join(DATA_DIR, "orders.json")
TICKETS_FILE = os.path.join(DATA_DIR, "tickets.json")
TOPUPS_FILE = os.path.join(DATA_DIR, "topups.json")

LOCAL_PHOTOS = {
    "1": os.path.join(os.path.dirname(os.path.abspath(__file__)), "katalog.jpg"),
    "2": os.path.join(os.path.dirname(os.path.abspath(__file__)), "privet.jpg"),
}

COUNTRY_PRICES = {
    "bd": ("🇧🇩 +880 Бангладеш", 150, 130),
    "uz": ("🇺🇿 +998 Узбекистан", 200, 180),
    "eg": ("🇪🇬 +20 Египет", 130, 100),
    "us": ("🇺🇸 +1 США", 100, 80),
    "gb": ("🇬🇧 +44 Великобритания", 150, 130),
    "in": ("🇮🇳 +91 Индия", 90, 75),
    "mm": ("🇲🇲 +95 Мьянма", 90, 75),
    "de": ("🇩🇪 +49 Германия", 400, 350),
    "gr": ("🇬🇷 +30 Греция", 350, 300),
}

STATUS_RU = {
    "pending": "ожидание",
    "done": "выполнен",
    "cancelled": "отменён",
    "open": "открыт",
    "answered": "ответ получен",
    "closed": "закрыт",
}
