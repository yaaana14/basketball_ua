from fix_teams import clean_name, key
from config import API_KEY  # Підключаємо ключ API
import requests  # Підключаємо бібліотеку HTTP-запитів
import re  # Підключаємо пошук за шаблоном
import time  # Підключаємо бібліотеку часу
import sqlite3  # Підключаємо SQLite
from bs4 import BeautifulSoup  # Підключаємо парсер HTML
from database import get_db_connection  # Підключаємо базу даних


# Адреса API Федерації баскетболу України
url = "https://widgets.baskethotel.com/widget-service/show"


# Функція перетворення тексту на число
def number(value):

    value = value.strip()  # Прибираємо зайві пробіли

    if value in ("", "-", "—"):  # Перевіряємо порожні значення
        return None  # Позначаємо відсутність інформації

    return float(value.replace(",", "."))  # Перетворюємо текст на число


# Функція перетворення ігрового часу
def get_minutes(value):

    if value in ("", "-", "—"):  # Перевіряємо наявність часу
        return None  # Повертаємо порожнє значення

    minutes, seconds = value.split(":")  # Розділяємо хвилини та секунди

    return int(minutes) + int(seconds) / 60  # Перетворюємо час на хвилини


# Функція нормалізації назв команд
def normalize(value):

    # Очищаємо назву команди
    value = key(value)

    # Замінюємо латинську літеру
    value = value.replace("i", "і")

    # Прибираємо скорочення міста
    value = value.replace("м.", "")

    # Прибираємо розділові знаки
    return "".join(
        c for c in value if c.isalnum()
    )


# Функція уточнення назви чемпіонату
# Функція нормалізації назв чемпіонатів
def normalize_league(league, league_id=None):

    # Прибираємо зайві пробіли
    league = " ".join(league.split())

    # Переводимо назву в нижній регістр
    key = league.casefold()

    # Словник альтернативних назв чемпіонатів
    aliases = {
        "суперліга жінки": "Жіноча Суперліга",
        "суперліга (жінки)": "Жіноча Суперліга",
        "жіноча суперліга": "Жіноча Суперліга",

        "суперліга чоловіки": "Чоловіча Суперліга",
        "суперліга (чоловіки)": "Чоловіча Суперліга",
        "чоловіча суперліга": "Чоловіча Суперліга",

        "вища ліга жінки": "Жіноча Вища ліга",
        "вища ліга (жінки)": "Жіноча Вища ліга",
        "жіноча вища ліга": "Жіноча Вища ліга",

        "вища ліга чоловіки": "Чоловіча Вища ліга",
        "вища ліга (чоловіки)": "Чоловіча Вища ліга",
        "чоловіча вища ліга": "Чоловіча Вища ліга"
    }

    # Повертаємо уніфіковану назву
    if key in aliases:
        return aliases[key]

    # Уточнюємо чемпіонат за ідентифікатором
    if key in ("суперліга", "вища ліга"):

        name = {
            "суперліга": "Суперліга",
            "вища ліга": "Вища ліга"
        }[key]

        if str(league_id) in ("224", "8185"):
            return "Чоловіча " + name

        if str(league_id) in ("32079", "10843"):
            return "Жіноча " + name

    # Інші чемпіонати залишаємо без змін
    return league


# Функція отримання заголовків таблиці
def get_headers(table):

    header_rows = []  # Створюємо список рядків заголовків

    # Перебираємо рядки таблиці
    for row in table.find_all("tr"):

        if row.find("th"):  # Перевіряємо наявність заголовків
            header_rows.append(row)

        elif row.find("td"):  # Зупиняємося на статистичних даних
            break

    grid = {}  # Створюємо словник комірок заголовків

    # Перебираємо рядки заголовків
    for row_index, row in enumerate(header_rows):

        column = 0  # Початковий номер стовпця

        # Перебираємо комірки заголовка
        for cell in row.find_all("th"):

            # Пропускаємо вже зайняті стовпці
            while (row_index, column) in grid:
                column += 1

            text = cell.get_text(" ", strip=True).casefold()  # Назва заголовка

            colspan = int(cell.get("colspan", 1))  # Кількість об'єднаних стовпців

            rowspan = int(cell.get("rowspan", 1))  # Кількість об'єднаних рядків

            # Заповнюємо всі позиції об'єднаної комірки
            for r in range(row_index, row_index + rowspan):

                for c in range(column, column + colspan):

                    grid[(r, c)] = text  # Записуємо заголовок

            column += colspan  # Переходимо до наступного стовпця

    if not grid:  # Перевіряємо наявність заголовків
        return []

    width = max(c for r, c in grid) + 1  # Визначаємо ширину таблиці

    headers = []  # Створюємо список готових заголовків

    # Перебираємо всі стовпці
    for column in range(width):

        parts = []  # Частини заголовка

        # Перебираємо рівні заголовків
        for row_index in range(len(header_rows)):

            text = grid.get((row_index, column), "")  # Отримуємо текст

            if text and text not in parts:
                parts.append(text)  # Додаємо частину заголовка

        headers.append(" ".join(parts))  # Об'єднуємо заголовок

    return headers  # Повертаємо список заголовків


# Функція отримання значення за назвою стовпця
def get_value(data, *names):

    for name in names:  # Перебираємо можливі назви

        if name in data:  # Перевіряємо наявність стовпця
            return data[name]  # Повертаємо його значення

    return ""  # Повертаємо порожній рядок


# Функція розрахунку відсотка влучань
def get_fg_percent(two, three):

    # Перевіряємо наявність інформації про кидки
    if "/" not in two or "/" not in three:
        return None

    made_two, attempts_two = two.split("/")  # Двоочкові кидки

    made_three, attempts_three = three.split("/")  # Триочкові кидки

    made_two = number(made_two)  # Кількість двоочкових влучань

    attempts_two = number(attempts_two)  # Кількість двоочкових спроб

    made_three = number(made_three)  # Кількість триочкових влучань

    attempts_three = number(attempts_three)  # Кількість триочкових спроб

    # Перевіряємо повноту інформації
    if None in (made_two, attempts_two, made_three, attempts_three):
        return None

    made = made_two + made_three  # Загальна кількість влучань

    attempts = attempts_two + attempts_three  # Загальна кількість спроб

    if attempts == 0:  # Уникаємо ділення на нуль
        return None

    return round(made / attempts * 100, 1)  # Розраховуємо відсоток


# Функція завантаження історії кар'єри одного гравця
def load_career(source):

    player_id = re.search(r"player-(\d+)", source)  # ID гравця

    league_id = re.search(r"league-(\d+)", source)  # ID чемпіонату

    season_id = re.search(r"season_id=(\d+)", source)  # ID сезону

    # Перевіряємо правильність посилання
    if not player_id or not league_id or not season_id:
        return []

    # Формуємо параметри запиту до ФБУ
    params = {
        "api": API_KEY,
        "lang": "uk",
        "request[0][container]": "5-100-tab-container",
        "request[0][widget]": 100,
        "request[0][part]": "career",
        "request[0][param][player_id]": player_id.group(1),
        "request[0][param][league_id]": league_id.group(1),
        "request[0][param][season_id]": season_id.group(1),
        "request[0][param][group_by_league]": 1,
        "request[0][param][avgtot]": 0,
        "request[0][param][stage]": 0
    }

    response = requests.get(url, params=params, timeout=30)  # Надсилаємо запит

    response.raise_for_status()  # Перевіряємо успішність запиту

    html = response.text.replace(r'\"', '"')  # Відновлюємо лапки

    html = html.replace(r'\/', '/')  # Відновлюємо символи

    html = html.replace(r'\r', '')  # Прибираємо службові символи

    html = html.replace(r'\n', '\n')  # Відновлюємо перенесення рядків

    soup = BeautifulSoup(html, "html.parser")  # Обробляємо HTML

    # Знаходимо контейнер клубної кар'єри
    container = soup.select_one(
        '[id$="career-club-competitions-container"]'
    )

    if container is None:  # Перевіряємо наявність контейнера
        return []

    records = []  # Створюємо список записів кар'єри

    # Перебираємо блоки чемпіонатів
    for holder in container.select(".mbt-holder"):

        title = holder.select_one(".mbt-holder-headline .mbt-text")  # Назва ліги

        if title is None:  # Перевіряємо заголовок
            continue

        league = title.get_text(strip=True)  # Отримуємо назву ліги

        league = normalize_league(league, league_id.group(1))  # Уточнюємо назву

        # Пропускаємо блоки без конкретної назви чемпіонату
        if league.casefold() in (
            "",
            "не вказано",
            "club competitions",
            "клубні змагання"
        ):
            continue

        # Перебираємо таблиці чемпіонату
        for table in holder.find_all("table"):

            headers = get_headers(table)  # Отримуємо заголовки стовпців

            if not headers:  # Перевіряємо наявність заголовків
                continue

            # Перебираємо рядки статистики
            for row in table.select("tr.row1, tr.row2"):

                cells = row.find_all("td")  # Отримуємо комірки

                # Перевіряємо відповідність комірок заголовкам
                if len(cells) != len(headers):
                    continue

                # Отримуємо текст усіх комірок
                values = [
                    cell.get_text(strip=True)
                    for cell in cells
                ]

                data = dict(zip(headers, values))  # Об'єднуємо заголовки та дані

                season = get_value(data, "сезон")  # Отримуємо сезон

                team = get_value(data, "команда")  # Отримуємо назву команди

                # Пропускаємо підсумкові рядки
                if not re.fullmatch(r"\d{4}-\d{4}", season):
                    continue

                if not team:  # Перевіряємо наявність команди
                    continue

                # Уніфікуємо написання назви КІВС-СКІФ
                team = clean_name(
                    team.replace("КIВС", "КІВС")
                )

                # Формуємо запис історії кар'єри
                record = {
                    "season": season,
                    "team": team,
                    "league": league,
                    "games": number(get_value(data, "ігри")),
                    "minutes": get_minutes(get_value(data, "хв")),
                    "points": number(get_value(data, "о")),
                    "rebounds": number(get_value(data, "пд з")),
                    "assists": number(get_value(data, "рп")),
                    "steals": number(get_value(data, "пх")),
                    "blocks": number(get_value(data, "бш", "бш з")),
                    "turnovers": number(get_value(data, "вт")),
                    "three_percent": number(get_value(data, "3 %")),
                    "ft_percent": number(get_value(data, "1 %")),
                    "efficiency": number(get_value(data, "ре")),
                    "fg_percent": get_fg_percent(
                        get_value(data, "2 з/к"),
                        get_value(data, "3 з/к")
                    )
                }

                records.append(record)  # Додаємо запис до списку

    return records  # Повертаємо історію кар'єри


# Функція збереження одного запису кар'єри
def save_record(conn, player_id, item):
    item = dict(item)

    item["team"] = clean_name(item["team"])

    item["league"] = normalize_league(item["league"])

    # Шукаємо команду з відповідною назвою чемпіонату
    clubs = conn.execute("""
        SELECT id, name
        FROM clubs
        WHERE league = ?
    """, (item["league"],)).fetchall()

    club_id = None  # Початковий ID команди

    # Перевіряємо наявні команди
    for club in clubs:

        if normalize(club["name"]) == normalize(item["team"]):

            club_id = club["id"]  # Використовуємо наявну команду

            break  # Завершуємо пошук

    # Якщо команди ще немає в базі
    if club_id is None:

        conn.execute("""
            INSERT OR IGNORE INTO clubs (name, league)
            VALUES (?, ?)
        """, (item["team"], item["league"]))

        # Отримуємо ID доданої команди
        club = conn.execute("""
            SELECT id
            FROM clubs
            WHERE name = ?
            AND league = ?
        """, (item["team"], item["league"])).fetchone()

        club_id = club["id"]  # Зберігаємо ID команди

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
        item["season"]
    )).fetchone()

    # Шукаємо старі записи з невідомим чемпіонатом
    unknown = conn.execute("""
        SELECT
            career.id,
            clubs.name,
            statistics.games,
            statistics.minutes
        FROM career
        JOIN clubs ON career.club_id = clubs.id
        LEFT JOIN statistics ON career.id = statistics.career_id
        WHERE career.player_id = ?
        AND career.season = ?
        AND clubs.league = 'Не вказано'
    """, (
        player_id,
        item["season"]
    )).fetchall()

    matches = []  # Список підтверджених збігів

    # Перебираємо записи з невідомим чемпіонатом
    for old in unknown:

        if normalize(old["name"]) != normalize(item["team"]):
            continue  # Пропускаємо інші команди

        if old["games"] is None or item["games"] is None:
            continue  # Пропускаємо неповні дані

        if old["games"] != item["games"]:
            continue  # Перевіряємо кількість матчів

        if old["minutes"] is None or item["minutes"] is None:
            continue  # Перевіряємо наявність часу

        # Допускаємо різницю до двох секунд
        if abs(old["minutes"] - item["minutes"]) <= 2 / 60:

            matches.append(old)  # Додаємо підтверджений збіг

    # Якщо правильного запису ще немає
    if career is None:

        # Створюємо запис історії кар'єри
        cursor = conn.execute("""
            INSERT INTO career (
                player_id,
                club_id,
                season
            )
            VALUES (?, ?, ?)
        """, (
            player_id,
            club_id,
            item["season"]
        ))

        career_id = cursor.lastrowid  # Отримуємо ID нового запису

        added = 1  # Позначаємо додавання запису

    else:

        career_id = career["id"]  # Використовуємо наявний запис

        added = 0  # Новий запис не створюємо

    # Зберігаємо статистику гравця
    conn.execute("""
        INSERT INTO statistics (
            career_id,
            games,
            minutes,
            points,
            rebounds,
            assists,
            steals,
            blocks,
            turnovers,
            fg_percent,
            three_percent,
            ft_percent,
            efficiency
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

        ON CONFLICT(career_id) DO UPDATE SET
            games = COALESCE(excluded.games, statistics.games),
            minutes = COALESCE(excluded.minutes, statistics.minutes),
            points = COALESCE(excluded.points, statistics.points),
            rebounds = COALESCE(excluded.rebounds, statistics.rebounds),
            assists = COALESCE(excluded.assists, statistics.assists),
            steals = COALESCE(excluded.steals, statistics.steals),
            blocks = COALESCE(excluded.blocks, statistics.blocks),
            turnovers = COALESCE(excluded.turnovers, statistics.turnovers),
            fg_percent = COALESCE(excluded.fg_percent, statistics.fg_percent),
            three_percent = COALESCE(excluded.three_percent, statistics.three_percent),
            ft_percent = COALESCE(excluded.ft_percent, statistics.ft_percent),
            efficiency = COALESCE(excluded.efficiency, statistics.efficiency)

    """, (
        career_id,
        item["games"],
        item["minutes"],
        item["points"],
        item["rebounds"],
        item["assists"],
        item["steals"],
        item["blocks"],
        item["turnovers"],
        item["fg_percent"],
        item["three_percent"],
        item["ft_percent"],
        item["efficiency"]
    ))

    # Показуємо можливі дублікати для подальшої перевірки
    if len(matches) == 1:

        print(
            "Можливий дублікат:",
            matches[0]["id"],
            "| Правильна ліга:",
            item["league"]
        )

    return added  # Повертаємо кількість доданих записів


# Головна функція оновлення історії кар'єри
def update_career():

    # Підключаємося до бази даних
    conn = get_db_connection()

    # Режим перевірки програми
    TEST_MODE = False

    # Перевіряємо вибраний режим
    if TEST_MODE:

        # Отримуємо одного гравця для перевірки
        players = conn.execute("""
            SELECT id, full_name, source_url
            FROM players
            WHERE id = 290
            AND source_url IS NOT NULL
        """).fetchall()

    else:

        # Отримуємо всіх баскетболістів
        players = conn.execute("""
            SELECT id, full_name, source_url
            FROM players
            WHERE source_url IS NOT NULL
            ORDER BY id
        """).fetchall()

    # Створюємо лічильники результатів
    total_added = 0
    total_processed = 0
    total_errors = 0

    # Виводимо кількість гравців
    print("Гравців для обробки:", len(players))

    # Перебираємо всіх гравців
    for index, player in enumerate(players, start=1):

        try:

            # Завантажуємо історію кар'єри
            records = load_career(player["source_url"])

            # Перевіряємо наявність інформації
            if not records:

                print("Історію не отримано:", player["full_name"])

                continue

            # Кількість нових записів гравця
            added = 0

            # Перебираємо записи кар'єри
            for item in records:

                # Зберігаємо запис у базі даних
                added += save_record(conn, player["id"], item)

                # Виводимо інформацію про чемпіонат
                print(
                    item["season"],
                    "|", item["team"],
                    "|", item["league"],
                    "| Ігри:", item["games"]
                )

            # Зберігаємо зміни
            conn.commit()

            # Оновлюємо лічильники
            total_added += added
            total_processed += len(records)

            # Виводимо прогрес обробки
            print(
                f"[{index}/{len(players)}]",
                player["full_name"],
                "| Отримано:", len(records),
                "| Додано:", added
            )

        # Обробляємо помилки HTTP-запитів
        except requests.RequestException as error:

            # Скасовуємо незбережені зміни
            conn.rollback()

            # Збільшуємо лічильник помилок
            total_errors += 1

            # Виводимо повідомлення про помилку
            print("Помилка запиту:", player["full_name"], error)

            # Перевіряємо обмеження доступу до API
            if error.response is not None:

                if error.response.status_code in (403, 429):

                    print("API обмежило доступ. Зупиняємо імпорт.")

                    break

        # Обробляємо помилки даних
        except (ValueError, TypeError, sqlite3.Error) as error:

            # Скасовуємо незбережені зміни
            conn.rollback()

            # Збільшуємо лічильник помилок
            total_errors += 1

            # Виводимо інформацію про помилку
            print("Помилка даних:", player["full_name"], error)

        finally:

            # Робимо паузу між запитами
            time.sleep(1)

    # Закриваємо підключення до бази
    conn.close()

    # Виводимо підсумки роботи програми
    print("----------------------------------------")
    print("Обробку завершено!")
    print("Оброблено записів:", total_processed)
    print("Додано нових записів:", total_added)
    print("Кількість помилок:", total_errors)
    print("----------------------------------------")

    # Повідомляємо планувальник про помилки
    if total_errors > 0:

        raise RuntimeError("Оновлення кар'єри завершено з помилками")


# Перевіряємо, чи запущено файл напряму
if __name__ == "__main__":

    # Запускаємо оновлення історії кар'єри
    update_career()