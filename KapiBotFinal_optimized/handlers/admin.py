# handlers/admin.py
from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.filters import Command
from config import ADMIN_ID, CATEGORIES
from database import execute_query, fetch_query
from states import AddSoftwareStates, EditSoftwareStates
from keyboards import create_categories_keyboard
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

router = Router()

@router.message(Command("spisok"))
async def spisok_handler(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("🚫 Доступ запрещен.")
        return

    softwares = await fetch_query("SELECT custom_id, name FROM softwares")
    if not softwares:
        await message.answer("Список софта пуст.")
        return

    text = "\n".join(f"{row[1]} - {row[0]}" for row in softwares)
    await message.answer(text)

# Обработчики для команды /add
@router.message(Command("add"))
async def add_software(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await message.answer("🚫 Нет прав")
        return
    await message.answer("Введите название софта:")
    await state.set_state(AddSoftwareStates.waiting_for_name)

@router.message(AddSoftwareStates.waiting_for_name)
async def process_software_name(message: types.Message, state: FSMContext):
    await state.update_data(software_name=message.text)
    await message.answer("Введите описание (можно без файла).\nЕсли хотите приложить файл — отправьте документ с подписью-описанием.")
    await state.set_state(AddSoftwareStates.waiting_for_description_and_file)

@router.message(AddSoftwareStates.waiting_for_description_and_file, F.document)
async def process_description_and_file(message: types.Message, state: FSMContext):
    # Сохраняем идентификаторы исходного сообщения
    await state.update_data(
        source_chat_id=message.chat.id,
        source_message_id=message.message_id
    )
    await message.answer("Введите ID для софта:")
    await state.set_state(AddSoftwareStates.waiting_for_custom_id)



@router.message(AddSoftwareStates.waiting_for_description_and_file)
async def process_text_description(message: types.Message, state: FSMContext):
    """
    Поддержка варианта без файла: админ отправляет только текст-описание.
    Мы сохраняем message_id текста и двигаемся дальше.
    """
    await state.update_data(
        source_chat_id=message.chat.id,
        source_message_id=message.message_id
    )
    await message.answer("Введите ID для софта:")
    await state.set_state(AddSoftwareStates.waiting_for_custom_id)
@router.message(AddSoftwareStates.waiting_for_custom_id)
async def process_custom_id(message: types.Message, state: FSMContext):
    custom_id = message.text
    exists = await fetch_query("SELECT * FROM softwares WHERE custom_id = ?", (custom_id,))
    if exists:
        await message.answer("ID занят. Введите другой:")
        return
    await state.update_data(software_custom_id=custom_id)
    await message.answer("Выберите категорию:", reply_markup=create_categories_keyboard())
    await state.set_state(AddSoftwareStates.waiting_for_category)

@router.message(AddSoftwareStates.waiting_for_category, F.text.in_(CATEGORIES))
async def process_add_category(message: types.Message, state: FSMContext):
    data = await state.get_data()
    # Используем новые ключи: source_chat_id и source_message_id
    await execute_query(
        "INSERT INTO softwares (name, source_chat_id, source_message_id, category, custom_id) VALUES (?, ?, ?, ?, ?)",
        (data["software_name"], data["source_chat_id"], data["source_message_id"], message.text, data["software_custom_id"])
    )
    await state.clear()
    await message.answer("✅ Софт успешно добавлен!", reply_markup=create_categories_keyboard())


# Обработчики для команды /edit
@router.message(Command("edit"))
async def edit_software(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await message.answer("🚫 У вас нет прав на эту команду.")
        return

    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("📝 Используйте: /edit id_софта")
        return

    software_id = args[1]

    software = await fetch_query("SELECT * FROM softwares WHERE custom_id = ?", (software_id,))
    if not software:
        await message.answer("🔍 Софт не найден.")
        return

# Сохраняем в состояние реальный id записи и имя софта
    await state.update_data(software_db_id=software[0][0], software_name=software[0][1])

    # Сохраняем id и имя софта в состоянии
    await state.update_data(software_id=software_id, software_name=software[0][1])
    await message.answer(
        f"✏️ Редактирование: {software[0][1]}\nid: {software_id}\nВыберите параметр:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Название", callback_data="edit_name")],
            [InlineKeyboardButton(text="Описание и файл", callback_data="edit_desc_file")],
            [InlineKeyboardButton(text="ID", callback_data="edit_id")],
            [InlineKeyboardButton(text="Категория", callback_data="edit_category")]
        ])
    )
    await state.set_state(EditSoftwareStates.waiting_for_edit_choice)



@router.callback_query(EditSoftwareStates.waiting_for_edit_choice, F.data.startswith("edit_"))
async def process_edit_choice(callback: types.CallbackQuery, state: FSMContext):
    action = callback.data[len("edit_"):]  # Получаем всю строку после "edit_"
    
    if action == "name":
        await callback.message.answer("Введите новое название:")
        await state.set_state(EditSoftwareStates.waiting_for_new_name)
    elif action == "desc_file":
        await callback.message.answer("Отправьте новое описание и файл:")
        await state.set_state(EditSoftwareStates.waiting_for_new_description_and_file)
    elif action == "id":
        await callback.message.answer("Введите новый ID:")
        await state.set_state(EditSoftwareStates.waiting_for_new_custom_id)
    elif action == "category":
        await callback.message.answer("Выберите категорию:", reply_markup=create_categories_keyboard())
        await state.set_state(EditSoftwareStates.waiting_for_new_category)
    
    await callback.answer()


@router.message(EditSoftwareStates.waiting_for_new_name)
async def save_new_name(message: types.Message, state: FSMContext):
    data = await state.get_data()
    await execute_query(
        "UPDATE softwares SET name = ? WHERE custom_id = ?",
        (message.text, data["software_id"])
    )
    # Обновляем и состояние, чтобы последующие изменения тоже шли по новому имени,
    # если где-то используется data["software_name"]
    await state.update_data(software_name=message.text)
    await message.answer("✅ Название обновлено!")
    await state.clear()


# handlers/admin.py (измененный фрагмент для редактирования описания и файла)
@router.message(EditSoftwareStates.waiting_for_new_description_and_file, F.document)
async def save_new_desc_file(message: types.Message, state: FSMContext):
    data = await state.get_data()
    new_source_chat_id = message.chat.id
    new_source_message_id = message.message_id

    await execute_query(
        "UPDATE softwares SET source_chat_id = ?, source_message_id = ? WHERE custom_id = ?",
        (new_source_chat_id, new_source_message_id, data["software_id"])
    )
    await message.answer("✅ Описание и файл обновлены!")
    await state.clear()



@router.message(EditSoftwareStates.waiting_for_new_custom_id)
async def save_new_id(message: types.Message, state: FSMContext):
    data = await state.get_data()
    new_id = message.text

    exists = await fetch_query("SELECT * FROM softwares WHERE custom_id = ?", (new_id,))
    if exists:
        await message.answer("⚠️ Этот ID уже занят.")
        return

    await execute_query(
        "UPDATE softwares SET custom_id = ? WHERE custom_id = ?",
        (new_id, data["software_id"])
    )
    await message.answer("✅ ID обновлен!")
    await state.clear()



@router.message(EditSoftwareStates.waiting_for_new_category, F.text.in_(CATEGORIES))
async def save_new_category(message: types.Message, state: FSMContext):
    data = await state.get_data()
    await execute_query(
        "UPDATE softwares SET category = ? WHERE custom_id = ?",
        (message.text, data["software_id"])
    )
    await message.answer("✅ Категория обновлена!")
    await state.clear()

@router.message(Command("delete"))
async def delete_software(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("🚫 Доступ запрещен.")
        return

    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("📝 Используйте: /delete id_софта")
        return

    custom_id = args[1]  # Оставляем как строку, без преобразования в число
    result = await execute_query("DELETE FROM softwares WHERE custom_id = ?", (custom_id,))
    
    # Проверка, удалена ли запись
    if result and hasattr(result, "rowcount") and result.rowcount > 0:
        await message.answer("✅ Софт удален.")
    else:
        await message.answer("🔍 Софт не найден.")


