from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from database import add_word, get_word, search_words, get_all_words, delete_word, get_stats
from keyboards import main_menu_kb, cancel_kb, paginator_kb
from states import AddWordStates, AddMultipleStates, SearchStates, DeleteStates

router = Router()
PAGE_SIZE = 10


def is_group(message: Message) -> bool:
    return message.chat.type in ("group", "supergroup")


def author(message: Message) -> str:
    return message.from_user.first_name or message.from_user.username or "Аноним"


# ─────────────────────────────────────────────
# /start
# ─────────────────────────────────────────────

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    if is_group(message):
        await message.reply(
            f"👋 Привет! Я — <b>Общий Словарь</b> 📚\n\n"
            "<b>Команды:</b>\n"
            "/add слово — добавить одно слово\n"
            "/add слово1, слово2 — добавить несколько\n"
            "/find слово — найти слово\n"
            "/list — все слова\n"
            "/del слово — удалить слово\n"
            "/stat — статистика\n\n"
            "💡 Для удобного меню напиши боту <b>в личку</b>",
            parse_mode="HTML"
        )
    else:
        await message.answer(
            f"👋 Привет, <b>{message.from_user.first_name}</b>!\n\n"
            "Я — <b>Общий Словарь</b> 📚\n"
            "Слова общие — видят все участники чата.\n\n"
            "Выбери действие 👇",
            parse_mode="HTML",
            reply_markup=main_menu_kb()
        )


@router.message(Command("help"))
async def cmd_help(message: Message):
    if is_group(message):
        await message.reply(
            "<b>📖 Команды словаря:</b>\n\n"
            "/add слово — добавить одно слово\n"
            "/add слово1, слово2 — добавить несколько через запятую\n"
            "/find слово — найти слово\n"
            "/list — все слова\n"
            "/del слово — удалить слово\n"
            "/stat — статистика",
            parse_mode="HTML"
        )
    else:
        await message.answer(
            "<b>📖 Справка:</b>\n\n"
            "➕ <b>Добавить слово</b> — добавить одно слово\n"
            "📝 <b>Добавить несколько</b> — несколько через запятую или с новой строки\n"
            "🔍 <b>Найти слово</b> — поиск по словарю\n"
            "📖 <b>Все слова</b> — полный список\n"
            "🗑 <b>Удалить слово</b> — удалить слово\n"
            "📊 <b>Статистика</b> — сколько слов и топ участников",
            parse_mode="HTML",
            reply_markup=main_menu_kb()
        )


# ─────────────────────────────────────────────
# ГРУППА: /add /find /list /del /stat
# ─────────────────────────────────────────────

@router.message(Command("add"))
async def cmd_add(message: Message):
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        await message.reply(
            "✍️ Напиши слово после команды:\n"
            "<code>/add ганаша</code>\n"
            "или несколько:\n"
            "<code>/add ганаша, трюфель, пралине</code>",
            parse_mode="HTML"
        )
        return

    raw = parts[1].strip()
    words = [w.strip() for w in raw.split(",")] if "," in raw else [w.strip() for w in raw.splitlines()]
    words = [w for w in words if w]

    name = author(message)
    added, skipped = [], []
    for word in words:
        if len(word) > 100:
            skipped.append(f"{word} (слишком длинное)")
            continue
        if await add_word(word, name):
            added.append(word)
        else:
            skipped.append(word)

    lines = []
    if added:
        lines.append("✅ Добавлено: " + ", ".join(f"<b>{w}</b>" for w in added))
    if skipped:
        lines.append("⚠️ Уже есть: " + ", ".join(skipped))
    await message.reply("\n".join(lines), parse_mode="HTML")


@router.message(Command("find"))
async def cmd_find(message: Message):
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        await message.reply("🔍 Напиши: <code>/find слово</code>", parse_mode="HTML")
        return

    results = await search_words(parts[1].strip())
    if not results:
        await message.reply(f"😔 <b>{parts[1].strip()}</b> не найдено.", parse_mode="HTML")
        return
    if len(results) == 1:
        e = results[0]
        await message.reply(f"✅ <b>{e['word']}</b> — добавил {e['author_name']}", parse_mode="HTML")
        return
    text = f"🔍 Найдено ({len(results)}):\n" + "\n".join(f"• <b>{e['word']}</b> — {e['author_name']}" for e in results)
    await message.reply(text, parse_mode="HTML")


@router.message(Command("list"))
async def cmd_list(message: Message):
    await send_page(message, offset=0)


@router.message(Command("del"))
async def cmd_del(message: Message):
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        await message.reply("🗑 Напиши: <code>/del слово</code>", parse_mode="HTML")
        return
    word = parts[1].strip()
    if await delete_word(word):
        await message.reply(f"✅ Слово <b>{word}</b> удалено.", parse_mode="HTML")
    else:
        await message.reply(f"❌ <b>{word}</b> не найдено.", parse_mode="HTML")


@router.message(Command("stat"))
async def cmd_stat(message: Message):
    total, top = await get_stats()
    text = f"📊 <b>Статистика словаря</b>\n\n📚 Всего слов: <b>{total}</b>\n"
    if top:
        text += "\n🏆 <b>Кто больше всех добавил:</b>\n"
        medals = ["🥇", "🥈", "🥉"]
        for i, row in enumerate(top):
            medal = medals[i] if i < 3 else f"{i+1}."
            text += f"{medal} {row['author_name']} — {row['count']} сл.\n"
    if is_group(message):
        await message.reply(text, parse_mode="HTML")
    else:
        await message.answer(text, parse_mode="HTML", reply_markup=main_menu_kb())


# ─────────────────────────────────────────────
# ЛИЧКА: меню с кнопками
# ─────────────────────────────────────────────

@router.message(F.text == "❌ Отмена")
async def handle_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("❌ Отменено.", reply_markup=main_menu_kb())


# ── Добавить одно слово ──

@router.message(F.text == "➕ Добавить слово")
async def start_add_word(message: Message, state: FSMContext):
    await state.set_state(AddWordStates.waiting_for_word)
    await message.answer("✍️ Введите слово:", reply_markup=cancel_kb())


@router.message(AddWordStates.waiting_for_word)
async def do_add_word(message: Message, state: FSMContext):
    word = message.text.strip()
    await state.clear()
    if len(word) > 100:
        await message.answer("⚠️ Слово слишком длинное (макс. 100 символов).", reply_markup=main_menu_kb())
        return
    existing = await get_word(word)
    if existing:
        await message.answer(
            f"⚠️ Слово <b>{existing['word']}</b> уже есть!\nДобавил: {existing['author_name']}",
            parse_mode="HTML", reply_markup=main_menu_kb()
        )
        return
    if await add_word(word, author(message)):
        await message.answer(f"✅ Слово <b>{word}</b> добавлено!", parse_mode="HTML", reply_markup=main_menu_kb())
    else:
        await message.answer("⚠️ Это слово уже есть.", reply_markup=main_menu_kb())


# ── Добавить несколько ──

@router.message(F.text == "📝 Добавить несколько")
async def start_add_multiple(message: Message, state: FSMContext):
    await state.set_state(AddMultipleStates.waiting_for_words)
    await message.answer(
        "📝 Введите слова — каждое с новой строки или через запятую:\n\n"
        "<i>Пример: ганаша, трюфель, пралине</i>",
        parse_mode="HTML", reply_markup=cancel_kb()
    )


@router.message(AddMultipleStates.waiting_for_words)
async def do_add_multiple(message: Message, state: FSMContext):
    text = message.text.strip()
    await state.clear()
    raw_words = [w.strip() for w in text.split(",")] if "," in text else [w.strip() for w in text.splitlines()]
    raw_words = [w for w in raw_words if w]
    if not raw_words:
        await message.answer("⚠️ Не удалось распознать слова.", reply_markup=main_menu_kb())
        return
    name = author(message)
    added, skipped = [], []
    for word in raw_words:
        if len(word) > 100:
            skipped.append(f"{word} (длинное)")
            continue
        if await add_word(word, name):
            added.append(word)
        else:
            skipped.append(word)
    result = ""
    if added:
        result += f"✅ Добавлено ({len(added)}):\n" + "\n".join(f"• <b>{w}</b>" for w in added) + "\n\n"
    if skipped:
        result += f"⚠️ Уже есть ({len(skipped)}):\n" + "\n".join(f"• {w}" for w in skipped)
    await message.answer(result.strip(), parse_mode="HTML", reply_markup=main_menu_kb())


# ── Найти слово ──

@router.message(F.text == "🔍 Найти слово")
async def start_search(message: Message, state: FSMContext):
    await state.set_state(SearchStates.waiting_for_query)
    await message.answer("🔍 Введите слово для поиска:", reply_markup=cancel_kb())


@router.message(SearchStates.waiting_for_query)
async def do_search(message: Message, state: FSMContext):
    query = message.text.strip()
    await state.clear()
    results = await search_words(query)
    if not results:
        await message.answer(f"😔 <b>{query}</b> не найдено.", parse_mode="HTML", reply_markup=main_menu_kb())
        return
    if len(results) == 1:
        e = results[0]
        await message.answer(f"✅ <b>{e['word']}</b>\nДобавил: {e['author_name']}", parse_mode="HTML", reply_markup=main_menu_kb())
        return
    text = f"🔍 Найдено ({len(results)}):\n" + "\n".join(f"• <b>{e['word']}</b> — {e['author_name']}" for e in results)
    await message.answer(text, parse_mode="HTML", reply_markup=main_menu_kb())


# ── Все слова ──

@router.message(F.text == "📖 Все слова")
async def show_dictionary(message: Message):
    await send_page(message, offset=0)


# ── Удалить слово ──

@router.message(F.text == "🗑 Удалить слово")
async def start_delete(message: Message, state: FSMContext):
    await state.set_state(DeleteStates.waiting_for_word)
    await message.answer("🗑 Введите слово для удаления:", reply_markup=cancel_kb())


@router.message(DeleteStates.waiting_for_word)
async def do_delete(message: Message, state: FSMContext):
    word = message.text.strip()
    await state.clear()
    if await delete_word(word):
        await message.answer(f"✅ Слово <b>{word}</b> удалено.", parse_mode="HTML", reply_markup=main_menu_kb())
    else:
        await message.answer(f"❌ <b>{word}</b> не найдено.", parse_mode="HTML", reply_markup=main_menu_kb())


# ── Статистика (кнопка) ──

@router.message(F.text == "📊 Статистика")
async def show_stats(message: Message):
    total, top = await get_stats()
    text = f"📊 <b>Статистика словаря</b>\n\n📚 Всего слов: <b>{total}</b>\n"
    if top:
        text += "\n🏆 <b>Кто больше всех добавил:</b>\n"
        medals = ["🥇", "🥈", "🥉"]
        for i, row in enumerate(top):
            medal = medals[i] if i < 3 else f"{i+1}."
            text += f"{medal} {row['author_name']} — {row['count']} сл.\n"
    await message.answer(text, parse_mode="HTML", reply_markup=main_menu_kb())


# ─────────────────────────────────────────────
# Пагинация (общая для группы и лички)
# ─────────────────────────────────────────────

@router.callback_query(F.data.startswith("page:"))
async def paginate(callback: CallbackQuery):
    offset = int(callback.data.split(":")[1])
    await send_page(callback.message, offset=offset, edit=True)
    await callback.answer()


async def send_page(message: Message, offset: int = 0, edit: bool = False):
    words, total = await get_all_words(offset=offset, limit=PAGE_SIZE)
    if total == 0:
        text = "📭 Словарь пуст. Добавь первое слово!"
        if not edit:
            await message.answer(text)
        return
    page = offset // PAGE_SIZE + 1
    pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
    text = f"📖 <b>Общий словарь</b> (стр. {page}/{pages}, всего {total} сл.)\n\n"
    for i, e in enumerate(words, start=offset + 1):
        text += f"{i}. <b>{e['word']}</b> — {e['author_name']}\n"
    kb = paginator_kb(offset, total, PAGE_SIZE)
    if edit:
        await message.edit_text(text, parse_mode="HTML", reply_markup=kb)
    else:
        await message.answer(text, parse_mode="HTML", reply_markup=kb)


# ─────────────────────────────────────────────
# Fallback — только в личке, в группе молчим
# ─────────────────────────────────────────────

@router.message()
async def fallback(message: Message, state: FSMContext):
    if not is_group(message) and await state.get_state() is None:
        await message.answer("🤔 Используй меню 👇", reply_markup=main_menu_kb())
