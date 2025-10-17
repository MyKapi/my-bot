# middlewares/subscription_check.py
from __future__ import annotations

import logging
from typing import Callable, Awaitable, Any

from aiogram import BaseMiddleware, Bot, types, Router
from aiogram.enums import ChatType
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from config import CHANNEL_ID, ADMIN_ID
from utils import is_user_subscribed

logger = logging.getLogger(__name__)

# Глобальный флаг переключения проверки
SUBSCRIPTION_CHECK_ENABLED: bool = True

def _resolve_bot(event: types.TelegramObject, data: dict[str, Any]) -> Bot | None:
    """
    Универсальный способ получить Bot:
    1) из DI (data['bot']),
    2) из event.bot,
    3) из контекста Bot.get_current().
    """
    bot = data.get("bot")
    if isinstance(bot, Bot):
        return bot
    try:
        eb = getattr(event, "bot", None)
        if isinstance(eb, Bot):
            return eb
    except Exception:
        pass
    try:
        return Bot.get_current()
    except Exception:
        return None

class SubscriptionCheckMiddleware(BaseMiddleware):
    """
    Блокирует доступ к обработчикам в ЛС бота, если пользователь не состоит
    в целевом чате (канал/группа), когда проверка включена.
    Исключения:
      - сообщения/колбэки от ADMIN_ID,
      - команда /toggle_sub (для админа),
      - callback с data='check_subscription' (чтобы дать пользователю перепровериться).
    """
    async def __call__(
        self,
        handler: Callable[[types.TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: types.TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        try:
            # Если проверка выключена — пропускаем всё
            if not SUBSCRIPTION_CHECK_ENABLED:
                return await handler(event, data)

            message: types.Message | None = None
            callback: types.CallbackQuery | None = None
            user_id: int | None = None
            chat_type: ChatType | None = None

            if isinstance(event, types.Message):
                message = event
                user_id = message.from_user.id if message.from_user else None
                chat_type = message.chat.type

                # В группах/каналах мидлварь не мешает
                if chat_type != ChatType.PRIVATE:
                    return await handler(event, data)

                # Админ всегда проходит
                if user_id == ADMIN_ID:
                    return await handler(event, data)

                # Команда переключения — пропускаем (но обработчик проверит админа)
                if message.text and message.text.strip().startswith("/toggle_sub"):
                    return await handler(event, data)

                # Проверка подписки для всех остальных сообщений, включая /start
                bot = _resolve_bot(event, data)
                if bot and user_id and not await is_user_subscribed(bot, user_id):
                    kb = InlineKeyboardMarkup(inline_keyboard=[[
                        InlineKeyboardButton(text="✅ Проверить подписку", callback_data="check_subscription")
                    ]])
                    await message.answer(
                        f"Чтобы пользоваться ботом, подпишитесь на {CHANNEL_ID}",
                        reply_markup=kb,
                    )
                    return  # блокируем дальнейшие хэндлеры

                return await handler(event, data)

            if isinstance(event, types.CallbackQuery):
                callback = event
                user_id = callback.from_user.id if callback.from_user else None
                chat_type = callback.message.chat.type if callback.message else None

                if chat_type != ChatType.PRIVATE:
                    return await handler(event, data)
                if user_id == ADMIN_ID:
                    return await handler(event, data)

                # Не блокируем саму кнопку 'check_subscription' — ею пользователь подтверждает подписку
                if callback.data == "check_subscription":
                    return await handler(event, data)

                bot = _resolve_bot(event, data)
                if bot and user_id and not await is_user_subscribed(bot, user_id):
                    kb = InlineKeyboardMarkup(inline_keyboard=[[
                        InlineKeyboardButton(text="✅ Проверить подписку", callback_data="check_subscription")
                    ]])
                    await callback.message.answer(
                        f"Чтобы пользоваться ботом, подпишитесь на {CHANNEL_ID}",
                        reply_markup=kb,
                    )
                    return

                return await handler(event, data)

            # Все прочие типы апдейтов не блокируем
            return await handler(event, data)

        except Exception as e:
            logger.exception("Subscription middleware error: %s", e)
            return await handler(event, data)

# Роутер только для переключателя статуса проверки
router = Router()

@router.message(lambda m: m.text == "/toggle_sub")
async def toggle_subscription(message: types.Message):
    global SUBSCRIPTION_CHECK_ENABLED
    if message.from_user and message.from_user.id == ADMIN_ID:
        SUBSCRIPTION_CHECK_ENABLED = not SUBSCRIPTION_CHECK_ENABLED
        status = "включена" if SUBSCRIPTION_CHECK_ENABLED else "выключена"
        await message.answer(f"Проверка подписки {status}.")
    else:
        await message.answer("🚫 У вас нет прав.")
