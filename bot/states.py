# -*- coding: utf-8 -*-
"""Состояния FSM tuyon."""

from aiogram.dispatcher.filters.state import State, StatesGroup


class BuyStates(StatesGroup):
    captcha = State()


class SupportStates(StatesGroup):
    writing_ticket = State()


class AdminStates(StatesGroup):
    give_balance = State()
    broadcast = State()
    reply_ticket = State()
