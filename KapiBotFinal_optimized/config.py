# config.py
# Настройки бота. Значения можно переопределить через переменные окружения.
import os

def _getenv(name: str, default: str | int | None = None, cast=str):
    val = os.getenv(name)
    if val is None:
        return default
    # Приводим к строке и отбрасываем пустые/пробельные значения
    sval = str(val).strip()
    if sval == "":
        return default
    try:
        return cast(sval)
    except Exception:
        return default

# ⚠️ Для быстрого запуска оставляем значения по умолчанию,
# но настоятельно рекомендуем переопределять их через ENV/файл .env
TOKEN = _getenv("BOT_TOKEN", "")
ADMIN_ID = _getenv("ADMIN_ID", , int)
CHANNEL_ID = _getenv("CHANNEL_ID", "@Cheshire_codes")

CATEGORIES = [
    "Tik-Tok mod (последняя версия)",
    "Стрим. Сервисы",
    "Музыка",
    "Монтаж",
    "VPN",
    "Кастомизация",
    "Другое"
]

__all__ = ["TOKEN", "ADMIN_ID", "CHANNEL_ID", "CATEGORIES"]
