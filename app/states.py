from aiogram.fsm.state import State, StatesGroup


class ExpenseStates(StatesGroup):
    waiting_for_amount = State()
    waiting_for_description = State()
    waiting_for_target = State()
    waiting_for_receipt_decision = State()
    waiting_for_receipt_photo = State()
    waiting_for_confirmation = State()


class CategoryManagementStates(StatesGroup):
    waiting_for_new_category = State()
    waiting_for_category_to_delete = State()
    waiting_for_new_subcategory = State()
    waiting_for_subcategory_to_delete = State()
