from config import API_KEY  # Підключаємо ключ API
import requests  # Підключаємо бібліотеку для HTTP-запитів
import re  # Підключаємо пошук у тексті
import time  # Підключаємо бібліотеку для затримки
from bs4 import BeautifulSoup  # Підключаємо обробку HTML
from database import get_db_connection  # Підключаємо базу даних

# Адреса API ФБУ
url = "https://widgets.baskethotel.com/widget-service/show"

# Відповідність номерів ліг їхнім назвам у базі
leagues = {
    "224": "Чоловіча Суперліга",
    "8185": "Чоловіча Вища ліга",
    "32079": "Жіноча Суперліга",
    "10843": "Жіноча Вища ліга"
}

# Функція для порівняння назв команд
def normalize(text):
    return " ".join(text.lower().split())  # Прибираємо зайві пробіли та великі літери

# Функція для перетворення тексту на число
def number(value):
    if value in ("", "-", "—"):  # Перевіряємо відсутність даних
        return None  # Повертаємо порожнє значення
    return float(value.replace(",", "."))  # Перетворюємо на число

# Головна функція оновлення статистики
def update_statistics():
    conn = get_db_connection()  # Відкриваємо базу даних

    # Отримуємо список баскетболістів
    players = conn.execute("""
        SELECT id, full_name, source_url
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

        # Перевіряємо наявність необхідних параметрів
        if not fbu_id or not league_id or not season_id:
            continue  # Пропускаємо неправильне посилання

        league_name = leagues.get(league_id.group(1))  # Отримуємо назву ліги

        if not league_name:  # Перевіряємо назву ліги
            continue  # Пропускаємо невідому лігу

        # Формуємо параметри запиту
        params = {
            "api": API_KEY, 
            "lang": "uk",
            "request[0][container]": "5-100-tab-container",
            "request[0][widget]": 100,
            "request[0][part]": "game_by_game",
            "request[0][param][player_id]": fbu_id.group(1),
            "request[0][param][league_id]": league_id.group(1),
            "request[0][param][season_id]": season_id.group(1),
            "request[0][param][group_by_league]": 0
        }

        try:  # Обробляємо можливі помилки

            response = requests.get(url, params=params, timeout=30)  # Завантажуємо статистику

            response.raise_for_status()  # Перевіряємо відповідь сервера

            html = response.text.replace(r'\"', '"')  # Відновлюємо лапки
            html = html.replace(r'\/', '/')  # Відновлюємо теги
            html = html.replace(r'\r', '')  # Прибираємо службові символи
            html = html.replace(r'\n', '\n')  # Відновлюємо рядки

            soup = BeautifulSoup(html, "html.parser")  # Обробляємо HTML

            # Отримуємо записи кар'єри поточного гравця
            careers = conn.execute("""
                SELECT career.id, clubs.name
                FROM career
                JOIN clubs ON career.club_id = clubs.id
                WHERE career.player_id = ?
                AND clubs.league = ?
                AND career.season = '2026-2027'
            """, (player["id"], league_name)).fetchall()

            # Перебираємо блоки статистики
            for holder in soup.select(".mbt-holder"):

                headline = holder.select_one(".mbt-holder-headline .mbt-text")  # Заголовок

                if headline is None:  # Перевіряємо наявність заголовка
                    continue  # Пропускаємо блок

                title = headline.get_text(strip=True)  # Отримуємо текст заголовка

                # Шукаємо лише підсумкову статистику
                if not title.lower().startswith("підсумок статистики -"):
                    continue  # Пропускаємо інші таблиці

                team_name = title.split(" - ", 1)[1].strip()  # Отримуємо назву команди

                matches = []  # Створюємо список відповідних записів кар'єри

                # Шукаємо команду в базі даних
                for career in careers:
                    if normalize(career["name"]) == normalize(team_name):
                        matches.append(career["id"])  # Зберігаємо ID запису

                if len(matches) != 1:  # Перевіряємо однозначність команди
                    print("Не знайдено команду:", player["full_name"], team_name)
                    continue  # Не записуємо сумнівні дані

                career_id = matches[0]  # Отримуємо ID запису кар'єри

                row = holder.select_one("table.mbt-table tr.row1")  # Знаходимо статистику

                if row is None:  # Перевіряємо наявність рядка
                    continue  # Пропускаємо блок

                values = []  # Створюємо список показників

                for cell in row.find_all("td"):  # Перебираємо комірки
                    values.append(cell.get_text(strip=True))  # Зберігаємо значення

                if len(values) != 19:  # Перевіряємо кількість показників
                    continue  # Пропускаємо таблицю іншої структури

                games = int(values[0])  # Кількість ігор

                minutes = None  # Початкове значення ігрового часу

                if ":" in values[1]:  # Перевіряємо формат часу
                    mins, secs = values[1].split(":")  # Розділяємо час
                    minutes = round(int(mins) + int(secs) / 60, 2)  # Перетворюємо на число

                rebounds = number(values[10])  # Підбирання
                assists = number(values[11])  # Передачі
                turnovers = number(values[13])  # Втрати
                steals = number(values[14])  # Перехоплення
                blocks = number(values[15])  # Блок-шоти
                efficiency = number(values[16])  # Ефективність
                points = number(values[18])  # Очки
                three_percent = number(values[5])  # Триочкові кидки
                ft_percent = number(values[7])  # Штрафні кидки

                fg_percent = None  # Загальний відсоток влучань

                # Перевіряємо наявність інформації про кидки
                if "/" in values[2] and "/" in values[4]:

                    two_made, two_attempts = values[2].split("/")  # Двоочкові
                    three_made, three_attempts = values[4].split("/")  # Триочкові

                    made = float(two_made) + float(three_made)  # Влучні кидки
                    attempts = float(two_attempts) + float(three_attempts)  # Усі кидки

                    if attempts > 0:  # Уникаємо ділення на нуль
                        fg_percent = round(made / attempts * 100, 1)

                # Записуємо статистику в базу даних
                conn.execute("""
                    INSERT INTO statistics (
                        career_id, games, minutes, points,
                        rebounds, assists, steals, blocks,
                        turnovers, fg_percent, three_percent,
                        ft_percent, efficiency
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(career_id) DO UPDATE SET
                        games = excluded.games,
                        minutes = excluded.minutes,
                        points = excluded.points,
                        rebounds = excluded.rebounds,
                        assists = excluded.assists,
                        steals = excluded.steals,
                        blocks = excluded.blocks,
                        turnovers = excluded.turnovers,
                        fg_percent = excluded.fg_percent,
                        three_percent = excluded.three_percent,
                        ft_percent = excluded.ft_percent,
                        efficiency = excluded.efficiency
                """, (
                    career_id, games, minutes, points,
                    rebounds, assists, steals, blocks,
                    turnovers, fg_percent, three_percent,
                    ft_percent, efficiency
                ))

                conn.commit()  # Зберігаємо зміни

                updated += 1  # Збільшуємо лічильник

                print(updated, player["full_name"], team_name)  # Показуємо прогрес

        except requests.RequestException as error:  # Обробляємо помилки мережі

            print("Помилка запиту:", player["full_name"], error)

            # Перевіряємо обмеження сервера
            if error.response is not None and error.response.status_code in (403, 429):
                break  # Зупиняємо завантаження

        except ValueError:  # Обробляємо неправильні числові дані
            print("Помилка даних:", player["full_name"])

        finally:  # Виконуємо після кожного запиту
            time.sleep(1)  # Робимо паузу між запитами

    conn.close()  # Закриваємо базу даних

    print("Оновлено записів статистики:", updated)  # Виводимо результат

# Перевіряємо, чи запущено файл напряму
if __name__ == "__main__":

    # Запускаємо оновлення статистики
    update_statistics()