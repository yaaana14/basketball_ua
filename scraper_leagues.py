from fix_teams import clean_name, key
from scraper_career import normalize_league
from config import API_KEY  # Підключаємо ключ API
import requests  # Підключаємо бібліотеку для HTTP-запитів
import re  # Підключаємо пошук у тексті
import time  # Підключаємо бібліотеку для затримки
from bs4 import BeautifulSoup  # Підключаємо обробку HTML
from database import get_db_connection  # Підключаємо базу даних

# Вказуємо адресу API
url = "https://widgets.baskethotel.com/widget-service/show"


# Функція для порівняння назв команд
def normalize(value):
    return key(value)


conn = get_db_connection()  # Підключаємося до бази даних

# Отримуємо всіх гравців
players = conn.execute("""
    SELECT id, full_name, gender, source_url
    FROM players
    WHERE source_url IS NOT NULL
""").fetchall()

updated = 0  # Лічильник оновлених записів

# Перебираємо всіх баскетболістів
for player in players:

    source = player["source_url"]  # Отримуємо посилання на профіль

    fbu_id = re.search(r"player-(\d+)", source)  # Знаходимо ID гравця
    league_id = re.search(r"league-(\d+)", source)  # Знаходимо ID ліги
    season_id = re.search(r"season_id=(\d+)", source)  # Знаходимо ID сезону

    if not fbu_id or not league_id or not season_id:  # Перевіряємо параметри
        continue  # Пропускаємо неправильне посилання

    # Формуємо параметри запиту
    params = {
        "api": API_KEY,  # Ключ API
        "lang": "uk",  # Українська мова
        "request[0][container]": "5-100-tab-container",  # Контейнер
        "request[0][widget]": 100,  # Номер віджета
        "request[0][part]": "career",  # Вкладка кар'єри
        "request[0][param][player_id]": fbu_id.group(1),  # ID гравця
        "request[0][param][league_id]": league_id.group(1),  # ID ліги
        "request[0][param][season_id]": season_id.group(1),  # ID сезону
        "request[0][param][group_by_league]": 1,  # Групуємо за лігами
        "request[0][param][avgtot]": 0,  # Середні показники
        "request[0][param][stage]": 0  # Усі етапи змагань
    }

    try:  # Обробляємо можливі помилки

        response = requests.get(url, params=params, timeout=30)  # Надсилаємо запит

        response.raise_for_status()  # Перевіряємо відповідь

        html = response.text.replace(r'\"', '"')  # Відновлюємо лапки
        html = html.replace(r'\/', '/')  # Відновлюємо HTML-теги
        html = html.replace(r'\r', '')  # Прибираємо службові символи
        html = html.replace(r'\n', '\n')  # Відновлюємо перенесення рядків

        soup = BeautifulSoup(html, "html.parser")  # Обробляємо HTML

        # Знаходимо всі блоки клубних чемпіонатів
        holders = soup.select(
            '[id$="career-club-competitions-container"] .mbt-holder'
        )

        # Створюємо словник чемпіонатів за сезонами та командами
        league_matches = {}

        # Перебираємо всі чемпіонати
        for holder in holders:

            # Знаходимо заголовок чемпіонату
            title = holder.select_one(".mbt-holder-headline .mbt-text")

            if title is None:  # Перевіряємо наявність заголовка
                continue  # Пропускаємо блок

            league_name = normalize_league(
                title.get_text(strip=True),
                league_id.group(1)
            )

            if not league_name:  # Перевіряємо назву
                continue  # Пропускаємо порожню назву

            # Знаходимо рядки таблиці
            rows = holder.select("table tr.row1, table tr.row2")

            for row in rows:  # Перебираємо рядки

                cells = row.find_all("td")  # Отримуємо комірки

                if len(cells) < 2:  # Перевіряємо кількість комірок
                    continue  # Пропускаємо неправильний рядок

                season = cells[0].get_text(strip=True)  # Отримуємо сезон

                team_name = clean_name(
                    cells[1].get_text(strip=True)
                )

                if not re.fullmatch(r"\d{4}-\d{4}", season):  # Перевіряємо сезон
                    continue  # Пропускаємо підсумковий рядок

                if not team_name:  # Перевіряємо назву команди
                    continue  # Пропускаємо порожній запис

                key = (season, normalize(team_name))  # Формуємо ключ пошуку

                if key not in league_matches:  # Перевіряємо наявність ключа
                    league_matches[key] = set()  # Створюємо множину ліг

                league_matches[key].add(league_name)  # Додаємо чемпіонат

        # Отримуємо записи кар'єри з невідомими лігами
        careers = conn.execute("""
            SELECT career.id, career.season, clubs.name
            FROM career
            JOIN clubs ON career.club_id = clubs.id
            WHERE career.player_id = ?
            AND clubs.league = 'Не вказано'
        """, (player["id"],)).fetchall()

        # Перебираємо записи, які потрібно уточнити
        for career in careers:

            # Формуємо ключ за сезоном та командою
            key = (career["season"], normalize(career["name"]))

            leagues = league_matches.get(key, set())  # Отримуємо знайдені ліги

            if len(leagues) != 1:  # Перевіряємо однозначність збігу
                continue  # Не змінюємо сумнівні записи

            league_name = next(iter(leagues))  # Отримуємо назву чемпіонату

            # Уточнюємо назву Суперліги за статтю гравця
            if league_name == "Суперліга":

                if league_id.group(1) in ("224", "8185"):
                    league_name = "Чоловіча Суперліга"  # Чоловічий чемпіонат

                elif league_id.group(1) in ("32079", "10843"):
                    league_name = "Жіноча Суперліга"  # Жіночий чемпіонат

            # Уточнюємо назву Вищої ліги
            if league_name == "Вища ліга":

                if league_id.group(1) in ("224", "8185"):
                    league_name = "Чоловіча Вища ліга"  # Чоловічий чемпіонат

                elif league_id.group(1) in ("32079", "10843"):
                    league_name = "Жіноча Вища ліга"  # Жіночий чемпіонат

            # Додаємо клуб із правильною назвою чемпіонату
            # Очищаємо назву команди
        team_name = clean_name(career["name"])

        # Отримуємо команди відповідного чемпіонату
        clubs = conn.execute("""
            SELECT id, name
            FROM clubs
            WHERE league = ?
        """, (league_name,)).fetchall()

        club = None

        # Шукаємо наявну команду
        for item in clubs:

            if normalize(item["name"]) == normalize(team_name):

                club = item
                break

        # Якщо команди немає, додаємо її
        if club is None:

            conn.execute("""
                INSERT OR IGNORE INTO clubs (name, league)
                VALUES (?, ?)
            """, (team_name, league_name))

            club = conn.execute("""
                SELECT id
                FROM clubs
                WHERE name = ?
                AND league = ?
            """, (team_name, league_name)).fetchone()

            # Перевіряємо, чи такий запис кар'єри вже існує
            existing = conn.execute("""
                SELECT id FROM career
                WHERE player_id = ?
                AND club_id = ?
                AND season = ?
            """, (
                player["id"], club["id"], career["season"]
            )).fetchone()

            if existing is not None:  # Перевіряємо наявність дубліката
                continue  # Не створюємо повторний запис

            # Оновлюємо клуб у записі кар'єри
            conn.execute("""
                UPDATE career
                SET club_id = ?
                WHERE id = ?
            """, (club["id"], career["id"]))

            updated += 1  # Збільшуємо лічильник

        conn.commit()  # Зберігаємо зміни

        print("Оброблено:", player["full_name"])  # Виводимо результат

    except requests.RequestException as error:  # Обробляємо помилки запиту

        print("Помилка:", player["full_name"], error)  # Виводимо помилку

        if error.response is not None and error.response.status_code in (403, 429):
            break  # Зупиняємося при обмеженні запитів

    finally:  # Виконуємо після кожного запиту

        time.sleep(1)  # Робимо паузу між запитами


conn.close()  # Закриваємо базу даних

print("Оновлено чемпіонатів:", updated)  # Виводимо підсумок
