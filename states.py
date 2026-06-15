from aiogram.fsm.state import State, StatesGroup


class AddWordStates(StatesGroup):
    waiting_for_word = State()


class AddMultipleStates(StatesGroup):
    waiting_for_words = State()


class SearchStates(StatesGroup):
    waiting_for_query = State()


class DeleteStates(StatesGroup):
    waiting_for_word = State()
