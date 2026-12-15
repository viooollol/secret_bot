# tuyon

Магазин виртуальных твинк-номеров для Telegram.'aiogram v2.

## Запуск

1. `pip install -r requirements.txt`
2. Скопируйте `.env.example` в `.env`, заполните токен
3. `python main.py`

## Файлы

| Файл | Назначение |
|------|------------|
| `main.py` | Точка входа, хендлеры |
| `config.py` | Настройки, цены, статусы |
| `storage.py` | Хранение данных (JSON) |
| `keyboards.py` | Все клавиатуры |
| `texts.py` | Все тексты |
| `states.py` | FSM-состояния |
| `lzt.py` | Заготовка для API LZT |

## Команды админа

- `/FROGactiv` — админ-панель
- `/give user_id сумма` — начислить рубли
- Фото: `katalog.jpg` (каталог) и `privet.jpg` (приветствие) лежат в папке

См. `ADMIN_GUIDE.md`.
