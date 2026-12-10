from config import API_KEY  # Підключаємо ключ API
import requests  # Підключаємо бібліотеку HTTP-запитів
import json  # Підключаємо роботу з JSON
import re  # Підключаємо пошук у тексті
import time  # Підключаємо затримку між запитами

from pathlib import Path  # Підключаємо роботу зі шляхами
from urllib.parse import urljoin  # Формуємо повні посилання
from bs4 import BeautifulSoup  # Підключаємо обробку HTML
from database import get_db_connection  # Підключаємо базу даних


# Визначаємо головну папку проєкту
BASE_DIR = Path(__file__).resolve().parent

# Визначаємо шлях до списку гравців
PLAYERS_FILE = BASE_DIR / "data" / "players.json"

# Адреса API ФБУ
API_URL = "https://widgets.baskethotel.com/widget-service/show"

# Функція отримання ID гравця з посилання
def get_fbu_id(url):

    # Перевіряємо наявність посилання
    if not url:
        return None

    # Знаходимо ID гравця
    match = re.search(r"player-(\d+)", url)

    # Повертаємо знайдений ID
    return match.group(1) if match else None


# Функція нормалізації тексту
def normalize(text):

    # Прибираємо зайві пробіли та різницю регістрів
    return " ".join(text.casefold().split())


# Функція завантаження характеристик гравця
def get_player_profile(player):

    # Створюємо словник характеристик
    profile = {
        "photo_url": None,
        "birth_date": None,
        "height": None,
        "weight": None,
        "position": None
    }

    # Формуємо параметри запиту до API
    params = {
        "api": API_KEY,
        "lang": "uk",
        "request[0][container]": "player",
        "request[0][widget]": 100,
        "request[0][param][player_id]": player["fbu_id"],
        "request[0][param][league_id]": player["league_id"],
        "request[0][param][season_id]": player["season_id"],
        "request[0][param][hide_nationality]": 1,
        "request[0][param][show_season_selector]": 1,
        "request[0][param][group_by_league]": 0,
        "request[0][param][player_picture_dimmensions]": "100x150"
    }

    # Формуємо заголовки запиту
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Referer": "https://fbu.ua/"
    }

    # Надсилаємо запит до API
    response = requests.get(
        API_URL,
        params=params,
        headers=headers,
        timeout=30
    )

    # Перевіряємо успішність запиту
    response.raise_for_status()

    # Отримуємо HTML-код
    html = response.text

    # Відновлюємо HTML-символи
    html = html.replace(r'\"', '"')
    html = html.replace(r"\'", "'")
    html = html.replace(r"\/", "/")
    html = html.replace(r"\r", "")
    html = html.replace(r"\n", "\n")

    # Обробляємо HTML
    soup = BeautifulSoup(html, "html.parser")

    # Знаходимо заголовок профілю
    headline = soup.select_one(".mbt-headline .mbt-text")

    # Перевіряємо, чи отримали профіль
    if not headline:
        raise ValueError("Не знайдено профіль гравця")

    # Знаходимо фотографію гравця
    photo = soup.select_one(".mbt-player-photo img")

    # Перевіряємо наявність фотографії
    if photo and photo.get("src"):

        # Формуємо повне посилання на фотографію
        profile["photo_url"] = urljoin(
            API_URL,
            photo["src"]
        )

    # Знаходимо блоки характеристик гравця
    info_blocks = soup.select(".mbt-player-info")

    # Об'єднуємо інформацію в один текст
    info_text = " ".join(
        block.get_text(" ", strip=True)
        for block in info_blocks
    )

    # Прибираємо зайві пробіли
    info_text = " ".join(info_text.split())

    # Шукаємо дату народження
    birth_match = re.search(
        r"(\d{1,2}[./]\d{1,2}[./]\d{4}|\d{4}-\d{2}-\d{2})",
        info_text
    )

    # Зберігаємо дату народження
    if birth_match:
        profile["birth_date"] = birth_match.group(1)

    # Шукаємо зріст гравця
    height_match = re.search(
        r"зріст\s*:\s*(\d+)",
        info_text,
        re.IGNORECASE
    )

    # Зберігаємо зріст
    if height_match:
        profile["height"] = int(height_match.group(1))

    # Шукаємо вагу гравця
    weight_match = re.search(
        r"вага\s*:\s*(\d+(?:[.,]\d+)?)",
        info_text,
        re.IGNORECASE
    )

    # Зберігаємо вагу
    if weight_match:
        profile["weight"] = float(
            weight_match.group(1).replace(",", ".")
        )

    # Шукаємо ігрову позицію
    position_match = re.search(
        r"позиція\s*:\s*(.*?)(?=\s*(?:зріст|вага|розмах рук|"
        r"дата народження|народився|народилася|громадянство|"
        r"національність|вік|команда)\s*:|$)",
        info_text,
        re.IGNORECASE
    )

    # Зберігаємо позицію
    if position_match:

        # Прибираємо зайві пробіли
        position = position_match.group(1).strip()

        # Перевіряємо наявність значення
        if position and position not in ("-", "—"):
            profile["position"] = position

    # Повертаємо характеристики гравця
    return profile


# Головна функція оновлення каталогу
def update_players():

    # Відкриваємо JSON-файл
    with open(PLAYERS_FILE, encoding="utf-8") as file:

        # Завантажуємо актуальний список гравців
        players = json.load(file)

    # Перевіряємо наявність даних
    if not players:
        raise ValueError("Список гравців порожній")

    # Підключаємося до бази даних
    conn = get_db_connection()

    # Створюємо лічильники
    added_players = 0
    updated_players = 0
    added_clubs = 0
    added_career = 0
    errors = 0

    # Створюємо словник наявних гравців
    existing_players = {}

    # Створюємо множину вже завантажених профілів
    loaded_profiles = set()

    try:

        # Отримуємо всіх гравців із бази
        database_players = conn.execute("""
            SELECT id, source_url
            FROM players
        """).fetchall()

        # Перебираємо гравців із бази
        for item in database_players:

            # Отримуємо ID гравця на ФБУ
            fbu_id = get_fbu_id(item["source_url"])

            # Перевіряємо наявність ID
            if fbu_id:

                # Перевіряємо, чи немає старих дублікатів
                if fbu_id in existing_players:
                    raise ValueError(
                        f"Знайдено дублікати ID ФБУ: {fbu_id}"
                    )

                # Зберігаємо відповідність ID
                existing_players[fbu_id] = item["id"]

        # Виводимо кількість записів для обробки
        print("Записів для обробки:", len(players))

        # Перебираємо актуальний список гравців
        for index, player in enumerate(players, start=1):

            # Отримуємо ID гравця на ФБУ
            fbu_id = str(player["fbu_id"])

            # Отримуємо ім'я гравця
            full_name = player["full_name"]

            # Отримуємо назву команди
            club_name = player["club"]

            # Отримуємо назву чемпіонату
            league_name = player["league"]

            # Отримуємо сезон
            season = player["season"]

            # Перевіряємо наявність гравця
            player_id = existing_players.get(fbu_id)

            # Запам'ятовуємо, чи гравець новий
            is_new_player = player_id is None

            # Створюємо порожній словник характеристик
            profile = {}

            # Завантажуємо профіль лише один раз за запуск
            if fbu_id not in loaded_profiles:

                try:

                    # Отримуємо характеристики з ФБУ
                    profile = get_player_profile(player)

                    # Запам'ятовуємо завантажений профіль
                    loaded_profiles.add(fbu_id)

                except requests.RequestException as error:

                    # Виводимо інформацію про помилку
                    print("Помилка профілю:", full_name, error)

                    # Збільшуємо лічильник помилок
                    errors += 1

                    # Зупиняємося при обмеженні запитів
                    if (
                        error.response is not None
                        and error.response.status_code in (403, 429)
                    ):
                        print("ФБУ обмежила кількість запитів.")
                        break

                except ValueError as error:

                    # Повідомляємо про неправильні дані
                    print("Помилка даних:", full_name, error)

                    # Збільшуємо лічильник помилок
                    errors += 1

                finally:

                    # Робимо паузу між запитами
                    time.sleep(1)

            try:

                # Якщо гравця ще немає в базі
                if is_new_player:

                    # Додаємо нового гравця
                    cursor = conn.execute("""
                        INSERT INTO players (
                            full_name,
                            gender,
                            birth_date,
                            height,
                            weight,
                            position,
                            photo_url,
                            source_url
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        full_name,
                        player["gender"],
                        profile.get("birth_date"),
                        profile.get("height"),
                        profile.get("weight"),
                        profile.get("position"),
                        profile.get("photo_url"),
                        player["source_url"]
                    ))

                    # Отримуємо ID нового гравця
                    player_id = cursor.lastrowid

                else:

                    # Оновлюємо характеристики наявного гравця
                    conn.execute("""
                        UPDATE players
                        SET
                            full_name = ?,
                            birth_date = COALESCE(?, birth_date),
                            height = COALESCE(?, height),
                            weight = COALESCE(?, weight),
                            position = COALESCE(?, position),
                            photo_url = COALESCE(?, photo_url)
                        WHERE id = ?
                    """, (
                        full_name,
                        profile.get("birth_date"),
                        profile.get("height"),
                        profile.get("weight"),
                        profile.get("position"),
                        profile.get("photo_url"),
                        player_id
                    ))

                # Отримуємо команди відповідного чемпіонату
                clubs = conn.execute("""
                    SELECT id, name
                    FROM clubs
                    WHERE league = ?
                """, (league_name,)).fetchall()

                # Початково команда не знайдена
                club_id = None

                # Перебираємо наявні команди
                for club in clubs:

                    # Порівнюємо назви команд
                    if normalize(club["name"]) == normalize(club_name):

                        # Зберігаємо ID команди
                        club_id = club["id"]

                        # Завершуємо пошук
                        break

                # Запам'ятовуємо, чи команда нова
                is_new_club = club_id is None

                # Якщо команди немає в базі
                if is_new_club:

                    # Додаємо нову команду
                    cursor = conn.execute("""
                        INSERT INTO clubs (
                            name,
                            country,
                            league
                        )
                        VALUES (?, ?, ?)
                    """, (
                        club_name,
                        "Україна",
                        league_name
                    ))

                    # Отримуємо ID нової команди
                    club_id = cursor.lastrowid

                # Перевіряємо наявність запису кар'єри
                career = conn.execute("""
                    SELECT id
                    FROM career
                    WHERE player_id = ?
                    AND club_id = ?
                    AND season = ?
                """, (
                    player_id,
                    club_id,
                    season
                )).fetchone()

                # Запам'ятовуємо, чи запис кар'єри новий
                is_new_career = career is None

                # Якщо такого запису ще немає
                if is_new_career:

                    # Додаємо новий запис кар'єри
                    conn.execute("""
                        INSERT INTO career (
                            player_id,
                            club_id,
                            season
                        )
                        VALUES (?, ?, ?)
                    """, (
                        player_id,
                        club_id,
                        season
                    ))

                # Зберігаємо всі зміни для гравця
                conn.commit()

                # Оновлюємо словник наявних гравців
                existing_players[fbu_id] = player_id

                # Перевіряємо, чи додано нового гравця
                if is_new_player:

                    # Збільшуємо лічильник
                    added_players += 1

                    # Виводимо повідомлення
                    print("НОВИЙ ГРАВЕЦЬ:", full_name)

                else:

                    # Збільшуємо лічильник оновлень
                    updated_players += 1

                # Перевіряємо, чи додано нову команду
                if is_new_club:

                    # Збільшуємо лічильник команд
                    added_clubs += 1

                    # Виводимо назву команди
                    print("НОВА КОМАНДА:", club_name)

                # Перевіряємо, чи додано запис кар'єри
                if is_new_career:

                    # Збільшуємо лічильник записів кар'єри
                    added_career += 1

                    # Виводимо інформацію
                    print(
                        "НОВИЙ ЗАПИС КАР'ЄРИ:",
                        full_name,
                        club_name,
                        season
                    )

                # Виводимо прогрес обробки
                print(
                    f"[{index}/{len(players)}] "
                    f"{full_name} | {club_name} | {league_name}"
                )

            except Exception as error:

                # Скасовуємо незбережені зміни
                conn.rollback()

                # Збільшуємо лічильник помилок
                errors += 1

                # Виводимо інформацію про помилку
                print("Помилка запису:", full_name, error)

    finally:

        # Закриваємо з'єднання з базою
        conn.close()

    # Виводимо підсумкову інформацію
    print("\n-----------------------------------")
    print("Обробку завершено!")
    print("Додано нових гравців:", added_players)
    print("Оновлено наявних записів:", updated_players)
    print("Додано нових команд:", added_clubs)
    print("Додано записів кар'єри:", added_career)
    print("Кількість помилок:", errors)
    print("-----------------------------------")

    # Повідомляємо планувальник про помилки
    if errors > 0:
        raise RuntimeError("Оновлення завершено з помилками")


# Перевіряємо, чи запущено файл напряму
if __name__ == "__main__":

    # Запускаємо оновлення каталогу
    update_players()