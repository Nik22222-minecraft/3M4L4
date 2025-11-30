# main.py
from telebot import TeleBot, types
from config import TOKEN, DATABASE
from logic import DB_Manager

bot = TeleBot(TOKEN)
manager = DB_Manager(DATABASE)
manager.fill_sample_data()

# ---------- Клавиатура главного меню ----------
def main_keyboard():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row(types.KeyboardButton("/all"), types.KeyboardButton("/random"))
    kb.row(types.KeyboardButton("/add"), types.KeyboardButton("/genre"))
    kb.row(types.KeyboardButton("/genres"), types.KeyboardButton("/delete"))
    kb.row(types.KeyboardButton("/update"), types.KeyboardButton("/help"))
    return kb

@bot.message_handler(commands=['start'])
def start_command(message):
    bot.send_message(
        message.chat.id,
        "Привет! Я бот-менеджер игр. Я помогу хранить игры, искать по жанру, "
        "выдавать случайную игру и т.д.\n\n"
        "Команды:\n"
        "/all - показать все игры\n"
        "/random - случайная игра (можно с фильтром)\n"
        "/add - добавить игру\n"
        "/genre - найти игры по жанру\n"
        "/genres - список доступных жанров\n"
        "/delete - удалить игру по id\n"
        "/update - обновить игру по id\n"
        "/help - помощь",
        reply_markup=main_keyboard()
    )

@bot.message_handler(commands=['help'])
def help_command(message):
    bot.send_message(message.chat.id, "Используй команды из меню. Для добавления используй /add.")

# ---------- Показать все игры ----------
@bot.message_handler(commands=['all'])
def cmd_all(message):
    games = manager.get_all_games()
    if not games:
        bot.send_message(message.chat.id, "База данных пуста.")
        return
    text_lines = ["Все игры:"]
    for g in games:
        gid, name, genre, platform, rating = g
        text_lines.append(f"{gid}. {name} | {genre} | {platform or '-'} | ⭐ {rating if rating is not None else '-'}")
    bot.send_message(message.chat.id, "\n".join(text_lines))

# ---------- Случайная игра (с опциональными фильтрами) ----------
@bot.message_handler(commands=['random'])
def cmd_random(message):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add("Без фильтра", "По жанру", "По платформе", "По рейтингу (минимум)")
    msg = bot.send_message(message.chat.id, "Выберите фильтр или 'Без фильтра':", reply_markup=kb)
    bot.register_next_step_handler(msg, random_step)

def random_step(message):
    choice = message.text
    if choice == "Без фильтра":
        g = manager.get_random_game()
        send_game_or_none(message.chat.id, g)
    elif choice == "По жанру":
        msg = bot.send_message(message.chat.id, "Введите жанр:")
        bot.register_next_step_handler(msg, random_by_genre)
    elif choice == "По платформе":
        msg = bot.send_message(message.chat.id, "Введите платформу (например: PC):")
        bot.register_next_step_handler(msg, random_by_platform)
    elif choice == "По рейтингу (минимум)":
        msg = bot.send_message(message.chat.id, "Введите минимальный рейтинг (например: 8.5):")
        bot.register_next_step_handler(msg, random_by_rating)
    else:
        bot.send_message(message.chat.id, "Не понял выбор. Вызови /random снова.", reply_markup=main_keyboard())

def random_by_genre(message):
    genre = message.text
    g = manager.get_random_game(genre=genre)
    send_game_or_none(message.chat.id, g)

def random_by_platform(message):
    platform = message.text
    g = manager.get_random_game(platform=platform)
    send_game_or_none(message.chat.id, g)

def random_by_rating(message):
    try:
        r = float(message.text)
    except:
        bot.send_message(message.chat.id, "Неверный формат. Введите число. Попробуйте /random снова.", reply_markup=main_keyboard())
        return
    g = manager.get_random_game(min_rating=r)
    send_game_or_none(message.chat.id, g)

def send_game_or_none(chat_id, g):
    if not g:
        bot.send_message(chat_id, "Не найдено игр по указанным фильтрам.", reply_markup=main_keyboard())
        return
    gid, name, genre, platform, rating = g
    text = f"🎲 Рекомендация:\n{gid}. {name}\nЖанр: {genre}\nПлатформа: {platform or '-'}\nРейтинг: {rating if rating is not None else '-'}"
    bot.send_message(chat_id, text, reply_markup=main_keyboard())

# ---------- Список жанров ----------
@bot.message_handler(commands=['genres'])
def cmd_genres(message):
    genres = manager.get_genres()
    if not genres:
        bot.send_message(message.chat.id, "Жанры не найдены.")
        return
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    # покажем кнопки жанров (макс 4 в ряд)
    for g in genres:
        kb.add(g)
    bot.send_message(message.chat.id, "Доступные жанры (нажми на жанр, чтобы посмотреть игры):", reply_markup=kb)
    bot.register_next_step_handler_by_chat_id(message.chat.id, handle_genre_from_keyboard)

def handle_genre_from_keyboard(message):
    genre = message.text
    games = manager.get_games_by_genre(genre)
    if not games:
        bot.send_message(message.chat.id, "Игр с таким жанром нет.", reply_markup=main_keyboard())
        return
    lines = [f"Игры в жанре {genre}:"]
    for (gid, name, g, platform, rating) in games:
        lines.append(f"{gid}. {name} | {platform or '-'} | ⭐ {rating if rating is not None else '-'}")
    bot.send_message(message.chat.id, "\n".join(lines), reply_markup=main_keyboard())

# ---------- Поиск по жанру командой ----------
@bot.message_handler(commands=['genre'])
def cmd_genre(message):
    msg = bot.send_message(message.chat.id, "Введите жанр:")
    bot.register_next_step_handler(msg, cmd_genre_step)

def cmd_genre_step(message):
    genre = message.text
    games = manager.get_games_by_genre(genre)
    if not games:
        bot.send_message(message.chat.id, "Игр с таким жанром нет.", reply_markup=main_keyboard())
        return
    lines = [f"Игры в жанре {genre}:"]
    for (gid, name, g, platform, rating) in games:
        lines.append(f"{gid}. {name} | {platform or '-'} | ⭐ {rating if rating is not None else '-'}")
    bot.send_message(message.chat.id, "\n".join(lines), reply_markup=main_keyboard())

# ---------- Добавление игры ----------
@bot.message_handler(commands=['add'])
def cmd_add(message):
    msg = bot.send_message(message.chat.id, "Введите название игры:")
    bot.register_next_step_handler(msg, add_get_name)

def add_get_name(message):
    name = message.text.strip()
    msg = bot.send_message(message.chat.id, "Введите жанр:")
    bot.register_next_step_handler(msg, add_get_genre, name)

def add_get_genre(message, name):
    genre = message.text.strip()
    msg = bot.send_message(message.chat.id, "Введите платформу (или '-' если нет):")
    bot.register_next_step_handler(msg, add_get_platform, name, genre)

def add_get_platform(message, name, genre):
    platform = message.text.strip()
    if platform == "-":
        platform = None
    msg = bot.send_message(message.chat.id, "Введите рейтинг (число) или '-' если нет:")
    bot.register_next_step_handler(msg, add_get_rating, name, genre, platform)

def add_get_rating(message, name, genre, platform):
    txt = message.text.strip()
    if txt == "-":
        rating = None
    else:
        try:
            rating = float(txt)
        except:
            bot.send_message(message.chat.id, "Неверный формат рейтинга. Повтори команду /add.", reply_markup=main_keyboard())
            return
    manager.add_game(name, genre, platform, rating)
    bot.send_message(message.chat.id, f"Игра '{name}' добавлена.", reply_markup=main_keyboard())

# ---------- Удаление игры ----------
@bot.message_handler(commands=['delete'])
def cmd_delete(message):
    msg = bot.send_message(message.chat.id, "Введите id игры, которую нужно удалить (посмотреть id можно через /all):")
    bot.register_next_step_handler(msg, delete_step)

def delete_step(message):
    try:
        gid = int(message.text.strip())
    except:
        bot.send_message(message.chat.id, "Неверный id. Попробуй снова: /delete", reply_markup=main_keyboard())
        return
    game = manager.get_game_by_id(gid)
    if not game:
        bot.send_message(message.chat.id, "Игра с таким id не найдена.", reply_markup=main_keyboard())
        return
    # подтверждение
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("Удалить", callback_data=f"del_confirm:{gid}"))
    kb.add(types.InlineKeyboardButton("Отмена", callback_data="del_cancel"))
    bot.send_message(message.chat.id, f"Вы уверены, что хотите удалить:\n{game[1]} ?", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data and c.data.startswith('del_'))
def callback_delete(call):
    data = call.data
    if data == "del_cancel":
        bot.answer_callback_query(call.id, "Отмена")
        bot.send_message(call.message.chat.id, "Удаление отменено.", reply_markup=main_keyboard())
    elif data.startswith("del_confirm:"):
        gid = int(data.split(":")[1])
        manager.delete_game(gid)
        bot.answer_callback_query(call.id, "Удалено")
        bot.send_message(call.message.chat.id, f"Игра {gid} удалена.", reply_markup=main_keyboard())

# ---------- Обновление игры ----------
@bot.message_handler(commands=['update'])
def cmd_update(message):
    msg = bot.send_message(message.chat.id, "Введите id игры, которую нужно обновить (посмотреть id можно через /all):")
    bot.register_next_step_handler(msg, update_get_id)

def update_get_id(message):
    try:
        gid = int(message.text.strip())
    except:
        bot.send_message(message.chat.id, "Неверный id. Попробуйте снова: /update", reply_markup=main_keyboard())
        return
    game = manager.get_game_by_id(gid)
    if not game:
        bot.send_message(message.chat.id, "Игра не найдена.", reply_markup=main_keyboard())
        return
    # показать текущее и предложить меню полей для обновления
    text = f"Текущие данные:\n{game[0]}. {game[1]} | {game[2]} | {game[3] or '-'} | ⭐ {game[4] if game[4] is not None else '-'}"
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add("Название", "Жанр")
    kb.add("Платформа", "Рейтинг")
    kb.add("Отмена")
    msg = bot.send_message(message.chat.id, text + "\n\nВыберите поле для обновления:", reply_markup=kb)
    bot.register_next_step_handler(msg, update_choose_field, gid)

def update_choose_field(message, gid):
    field = message.text.strip().lower()
    if field == "отмена":
        bot.send_message(message.chat.id, "Обновление отменено.", reply_markup=main_keyboard())
        return
    if field not in ("название", "жанр", "платформа", "рейтинг"):
        bot.send_message(message.chat.id, "Неизвестное поле. Попробуйте /update.", reply_markup=main_keyboard())
        return
    prompt = "Введите новое значение:"
    if field == "рейтинг":
        prompt = "Введите новый рейтинг (число) или '-' чтобы убрать рейтинг:"
    msg = bot.send_message(message.chat.id, prompt)
    bot.register_next_step_handler(msg, update_apply, gid, field)

def update_apply(message, gid, field):
    val = message.text.strip()
    kwargs = {}
    if field == "название":
        kwargs['name'] = val
    elif field == "жанр":
        kwargs['genre'] = val
    elif field == "платформа":
        kwargs['platform'] = None if val == "-" else val
    elif field == "рейтинг":
        if val == "-":
            kwargs['rating'] = None
        else:
            try:
                kwargs['rating'] = float(val)
            except:
                bot.send_message(message.chat.id, "Неверный формат рейтинга. Попробуйте /update.", reply_markup=main_keyboard())
                return
    manager.update_game(gid, **kwargs)
    bot.send_message(message.chat.id, "Данные обновлены.", reply_markup=main_keyboard())

# Запуск
if __name__ == "__main__":
    print("Бот запущен...")
    bot.infinity_polling()
