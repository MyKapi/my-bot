from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from config import CATEGORIES
from keyboards import create_software_keyboard
from states import AddSoftwareStates

router = Router()

@router.message(F.text.in_(CATEGORIES))
async def process_category_selection(message: types.Message, state: FSMContext):
    # Проверка подписки удалена — теперь middleware обрабатывает это централизованно
    current_state = await state.get_state()    
    if current_state == AddSoftwareStates.waiting_for_category.state:
        return
    await state.update_data(current_category=message.text, current_page=0)
    await message.answer(
        f"Категория: {message.text}",
        reply_markup=await create_software_keyboard(message.text)
    )
