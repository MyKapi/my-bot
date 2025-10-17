# states.py
from aiogram.fsm.state import State, StatesGroup

class AddSoftwareStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_description_and_file = State()
    waiting_for_custom_id = State()
    waiting_for_category = State()


class EditSoftwareStates(StatesGroup):
    waiting_for_edit_choice = State()  # Правильное название состояния
    waiting_for_new_name = State()
    waiting_for_new_description_and_file = State()
    waiting_for_new_custom_id = State()
    waiting_for_new_category = State()