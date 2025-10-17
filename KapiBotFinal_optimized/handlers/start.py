# handlers/start.py
from aiogram import types, Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.filters import CommandStart
from config import CHANNEL_ID
from keyboards import create_categories_keyboard
from database import fetch_query
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from utils import is_user_subscribed, invalidate_subscription_cache  # Для обработки callback'а

router = Router()

@router.message(CommandStart())
async def command_start_handler(message: types.Message, bot: Bot, state: FSMContext):
    user_id = message.from_user.id
    user_name = message.from_user.first_name

    # Если в команде передан дополнительный параметр (custom_id)
    args = message.text.split()
    if len(args) > 1:
        custom_id = args[1]
        software = await fetch_query("SELECT * FROM softwares WHERE custom_id = ?", (custom_id,))
        if software:
            await bot.copy_message(
                chat_id=message.chat.id,
                from_chat_id=software[0][2],       # source_chat_id
                message_id=software[0][3]           # source_message_id
            )
            return
        else:
            await message.answer(f"Софт с ID '{custom_id}' не найден.")
            return

    # Если дополнительных параметров нет – отправляем кнопки категорий
    await message.answer(
        f"👋 Привет, {user_name}!\nВыбери нужную категорию:",
        reply_markup=create_categories_keyboard()
    )

@router.callback_query(F.data == "check_subscription")
async def check_subscription_handler(callback: types.CallbackQuery, bot: Bot):
    user_id = callback.from_user.id
    # Сбрасываем кэш и повторно проверяем подписку
    invalidate_subscription_cache(user_id)
    if await is_user_subscribed(bot, user_id):
        await callback.message.edit_text("✅ Вы успешно подписались!", reply_markup=None)
        await callback.message.answer(
            "Выбери категорию:",
            reply_markup=create_categories_keyboard()
        )
    else:
        await callback.answer("❗ Вы ещё не подписались на канал.", show_alert=True)
