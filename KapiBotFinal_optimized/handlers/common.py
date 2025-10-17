from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from keyboards import create_categories_keyboard, create_software_keyboard
from database import fetch_query

router = Router()

@router.message(F.text == "О нас")
async def about_handler(message: types.Message):
    await message.answer(
        "<b>Основной канал:</b> @Cheshire_codes\n<b>Администратор:</b> @kapi_1337",
        parse_mode="HTML"
    )

@router.message(F.text)
async def process_text(message: types.Message, state: FSMContext):
    # Теперь проверка подписки выполняется централизованно через middleware

    if message.text == "Главная":
        await message.answer("Выбери категорию:", reply_markup=create_categories_keyboard())
        return
    
    data = await state.get_data()
    if message.text in ["Далее ➡️", "⬅️ Назад"]:
        page = data.get("current_page", 0)
        page += 1 if message.text == "Далее ➡️" else -1
        await state.update_data(current_page=page)
        await message.answer(
            f"Категория: {data['current_category']}",
            reply_markup=await create_software_keyboard(data['current_category'], page)
        )
        return
    
    software = await fetch_query("SELECT * FROM softwares WHERE name = ?", (message.text,))
    if software:
        # В таблице предполагается следующая структура:
        # id, name, source_chat_id, source_message_id, category, custom_id
        source_chat_id = software[0][2]
        source_message_id = software[0][3]
        await message.bot.copy_message(
            chat_id=message.chat.id,
            from_chat_id=source_chat_id,
            message_id=source_message_id
        )
    else:
        await message.answer("Софт не найден.")
