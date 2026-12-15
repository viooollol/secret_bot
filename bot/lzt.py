# -*- coding: utf-8 -*-
"""
Модуль для работы с API LZT (заглушки).
Замените функции на реальные запросы к API LZT.
"""

import os

LZT_API_KEY = os.getenv("LZT_API_KEY")
LZT_API_URL = os.getenv("LZT_API_URL", "https://api.lzt.example.com")


def get_balance():
    """Вернуть баланс на LZT."""
    # TODO: реализовать запрос к API LZT
    return 0.0


def get_countries():
    """Вернуть список стран."""
    # TODO: реализовать запрос к API LZT
    return []


def get_services(country: str):
    """Вернуть список сервисов для страны."""
    # TODO: реализовать запрос к API LZT
    return []


def get_price(country: str, service: str) -> int:
    """Вернуть цену в звёздах."""
    # TODO: реализовать запрос к API LZT
    return 10


def buy_number(country: str, service: str) -> dict | None:
    """
    Купить номер на LZT.
    Вернуть dict с номером и order_id, например:
    {"number": "+79001234567", "order_id": "12345"}
    """
    # TODO: реализовать запрос к API LZT
    return None


def get_code(order_id: str) -> str | None:
    """Проверить, пришёл ли SMS-код. Вернуть код или None."""
    # TODO: реализовать запрос к API LZT
    return None
