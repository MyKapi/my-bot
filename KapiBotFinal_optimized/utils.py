# utils.py
from __future__ import annotations
import time
import logging
from typing import Optional, Union
from aiogram import Bot
from aiogram.types import Chat, ChatMemberRestricted
from config import CHANNEL_ID

log = logging.getLogger(__name__)

# TTL-кеш результатов проверки: user_id -> (expires_ts, bool)
_SUB_CACHE: dict[int, tuple[float, bool]] = {}
_POS_TTL = 0.0  # 15 минут для положительного результата
_NEG_TTL = 5.0    # 5 секунд для отрицательного результата  # 15 минут

# Кеш резолва chat_id, чтобы не дёргать get_chat каждый раз
_RESOLVED_CHAT_ID: Optional[int] = None

def _maybe_int_chat_id(x: Union[str, int]) -> Union[str, int]:
    if isinstance(x, int):
        return x
    xs = str(x).strip()
    # Чистое число/ -100... → возвращаем int
    if xs.lstrip("-").isdigit():
        try:
            return int(xs)
        except Exception:
            return xs
    return xs  # оставляем @username или строку как есть

async def _resolve_chat_id(bot: Bot) -> int:
    global _RESOLVED_CHAT_ID
    if _RESOLVED_CHAT_ID is not None:
        return _RESOLVED_CHAT_ID

    target = _maybe_int_chat_id(CHANNEL_ID)
    try:
        # Если это @username или короткая строка — резолвим до numeric id
        chat: Chat = await bot.get_chat(target)
        _RESOLVED_CHAT_ID = chat.id
        return _RESOLVED_CHAT_ID
    except Exception as e:
        # Если get_chat по строке не удался, пробуем как число (на случай когда в конфиг попал '-100...'
        log.warning("get_chat(%r) failed: %r", target, e)
        if isinstance(target, str) and target.lstrip("-").isdigit():
            _RESOLVED_CHAT_ID = int(target)
            return _RESOLVED_CHAT_ID
        # Иначе — пробуем последний шанс: вернуть как есть и пусть упадёт в get_chat_member → False
        _RESOLVED_CHAT_ID = target  # type: ignore[assignment]
        return _RESOLVED_CHAT_ID  # может остаться строкой

async def is_user_subscribed(bot: Bot, user_id: int, force: bool = False) -> bool:
    now = time.time()
    cached = _SUB_CACHE.get(user_id)
    if not force and cached and cached[0] > now:
        return cached[1]

    try:
        chat_id = await _resolve_chat_id(bot)
        member = await bot.get_chat_member(chat_id, user_id)
        status = getattr(member, "status", None)
        ok = False
        if status in {"member", "administrator", "creator"}:
            ok = True
        elif status == "restricted":
            # В группах может быть restricted с is_member=True
            try:
                ok = isinstance(member, ChatMemberRestricted) and bool(getattr(member, "is_member", False))
            except Exception:
                ok = False
        else:
            ok = False

        _SUB_CACHE[user_id] = (now + (_POS_TTL if ok else _NEG_TTL), ok)
        return ok
    except Exception as e:
        # На приватных каналах/группах без прав у бота будет ошибка → False на короткое время
        log.error("is_user_subscribed failed for user %s: %r", user_id, e)
        _SUB_CACHE[user_id] = (now + _NEG_TTL, False)
        return False


def invalidate_subscription_cache(user_id: int) -> None:
    """Сброс кэша проверки подписки для конкретного пользователя."""
    try:
        _SUB_CACHE.pop(user_id, None)
    except Exception:
        pass
