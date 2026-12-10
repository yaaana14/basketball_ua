from fix_teams import clean_name, key
from config import API_KEY  # Підключаємо ключ API

# Підключаємо бібліотеку для HTTP-запитів
import requests

# Підключаємо бібліотеку для обробки HTML
from bs4 import BeautifulSoup

# Підключаємо бібліотеку для роботи зі шляхами
from pathlib import Path

# Підключаємо бібліотеку для роботи з JSON
import json

# Підключаємо бібліотеку для затримки між запитами
import time


# Визначаємо головну папку проєкту
BASE_DIR = Path(__file__).resolve().parent

# Визначаємо папку для збереження даних
DATA_DIR = BASE_DIR / "data"

# Створюємо папку, якщо вона відсутня
DATA_DIR.mkdir(exist_ok=True)

# Адреса API баскетбольної статистики
API_URL = "https://widgets.baskethotel.com/widget-service/show"


# Поточний ігровий сезон
SEASON = "2026-2027"


# Словник усіх основних чемпіонатів
LEAGUES = {
    224: (133338, "Чоловіча Суперліга", "Чоловіча"),
    8185: (133439, "Чоловіча Вища ліга", "Чоловіча"),
    32079: (133283, "Жіноча Суперліга", "Жіноча"),
    10843: (133284, "Жіноча Вища ліга", "Жіноча")
}


# Функція отримання актуального списку гравців
def parse_players():

    # Створюємо список для всіх гравців
    all_players = []

    # Створюємо множину для захисту від дублікатів
    seen_players = set()

    # Створюємо лічильник помилок
    errors = 0

    # Перебираємо всі чемпіонати
    for league_id, league_data in LEAGUES.items():

        # Отримуємо параметри чемпіонату
        season_id, league_name, gender = league_data

        # Виводимо назву поточного чемпіонату
        print(f"\nЗавантаження: {league_name}")

        # Формуємо параметри HTTP-запиту
        params = {
            "api": API_KEY,
            "lang": "uk",
            "request[0][container]": "players",
            "request[0][widget]": 105,
            "request[0][param][league_id]": league_id,
            "request[0][param][season_id]": season_id,
            "request[0][param][single_letter_mode]": 0,
            "request[0][param][team_link_visible]": 1,
            "request[0][param][game_link_visible]": 1,
            "request[0][param][player_link_visible]": 1,
            "request[0][param][team_link_handler]": "navigateTeam",
            "request[0][param][game_link_handler]": "navigateGame",
            "request[0][param][player_link_handler]": "navigatePlayer"
        }

        # Налаштовуємо заголовки запиту
        headers = {
            "User-Agent": "Mozilla/5.0",
            "Referer": "https://fbu.ua/"
        }

        try:

            # Надсилаємо запит до API
            response = requests.get(
                API_URL,
                params=params,
                headers=headers,
                timeout=30
            )

            # Перевіряємо успішність запиту
            response.raise_for_status()

            # Отримуємо текст відповіді
            html = response.text

            # Відновлюємо подвійні лапки
            html = html.replace(r'\"', '"')

            # Відновлюємо одинарні лапки
            html = html.replace(r"\'", "'")

            # Відновлюємо закриття HTML-тегів
            html = html.replace(r"\/", "/")

            # Відновлюємо перенесення рядків
            html = html.replace(r"\n", "\n")

            # Створюємо об'єкт BeautifulSoup
            soup = BeautifulSoup(html, "html.parser")

            # Знаходимо список команд
            team_options = soup.select(
                'select[id$="filter-team"] option[value]'
            )

            # Отримуємо назви команд
            teams = [
                option.get_text(strip=True)
                for option in team_options
                if option["value"]
            ]

            # Сортуємо назви команд за довжиною
            teams.sort(key=len, reverse=True)

            # Знаходимо посилання на гравців
            player_links = soup.select("a[player_id]")

            # Перевіряємо наявність гравців
            if not player_links:

                # Повідомляємо про відсутність даних
                print("Не знайдено гравців!")

                # Збільшуємо кількість помилок
                errors += 1

                # Переходимо до наступної ліги
                continue

            # Створюємо лічильник гравців ліги
            count = 0

            # Перебираємо всі посилання на гравців
            for link in player_links:

                # Отримуємо текст посилання
                text = link.get_text(strip=True)

                # Отримуємо ідентифікатор гравця
                player_id = link.get("player_id")

                # Отримуємо ідентифікатор сезону
                player_season_id = link.get("season_id")

                # Пропускаємо некоректні записи
                if not player_id or not text:
                    continue

                # Перевіряємо відповідність сезону
                if player_season_id != str(season_id):
                    continue

                # Початково зберігаємо весь текст
                full_name = text

                # Початково команда невідома
                club = None

                # Перебираємо назви команд
                for team in teams:

                    # Формуємо закінчення тексту
                    suffix = f" ({team})"

                    # Перевіряємо назву команди
                    if text.endswith(suffix):

                        # Відокремлюємо ПІБ гравця
                        full_name = text[:-len(suffix)].strip()

                        # Зберігаємо назву команди
                        club = team

                        # Завершуємо пошук
                        break

                # Пропускаємо записи без визначеної команди
                if not club or not full_name:
                    continue
                # Очищаємо назву клубу
                club = clean_name(club)

                # Формуємо ключ для перевірки дублікатів
                player_key = (
                    player_id,
                    league_id,
                    season_id,
                    key(club)
                )

                # Перевіряємо наявність такого запису
                if player_key in seen_players:
                    continue

                # Запам'ятовуємо оброблений запис
                seen_players.add(player_key)

                # Формуємо посилання на профіль ФБУ
                source_url = (
                    f"https://fbu.ua/statistics/"
                    f"league-{league_id}/player-{player_id}"
                    f"?season_id={season_id}"
                )

                # Створюємо словник гравця
                player = {
                    "fbu_id": player_id,
                    "full_name": full_name,
                    "gender": gender,
                    "club": club,
                    "league": league_name,
                    "league_id": league_id,
                    "season": SEASON,
                    "season_id": str(season_id),
                    "source_url": source_url
                }

                # Додаємо гравця до списку
                all_players.append(player)

                # Збільшуємо лічильник
                count += 1

            # Перевіряємо результат обробки ліги
            if count == 0:

                # Фіксуємо помилку обробки
                errors += 1

            # Виводимо кількість знайдених записів
            print(f"{league_name}: {count} записів")

        # Обробляємо помилки HTTP-запитів
        except requests.RequestException as error:

            # Виводимо інформацію про помилку
            print("Помилка завантаження:", error)

            # Збільшуємо лічильник помилок
            errors += 1

        # Робимо паузу між запитами
        finally:
            time.sleep(2)

    # Виводимо загальну кількість записів
    print("\n-----------------------------------")
    print("Знайдено записів:", len(all_players))
    print("Кількість помилок:", errors)

    # Перевіряємо успішність завантаження всіх ліг
    if errors > 0 or not all_players:

        # Зберігаємо попередній JSON без змін
        print("Попередні дані залишено без змін.")

        # Повідомляємо про невдале завантаження
        raise RuntimeError("Не вдалося завантажити всі ліги")

    # Формуємо шлях до JSON-файлу
    output_path = DATA_DIR / "players.json"

    # Формуємо шлях до тимчасового файлу
    temp_path = DATA_DIR / "players_temp.json"

    # Відкриваємо тимчасовий файл для запису
    with open(temp_path, "w", encoding="utf-8") as file:

        # Зберігаємо актуальний список гравців
        json.dump(
            all_players,
            file,
            ensure_ascii=False,
            indent=4
        )

    # Замінюємо старий JSON новим після успішного запису
    temp_path.replace(output_path)

    # Повідомляємо про успішне завершення
    print("Дані збережено у data/players.json")

    # Повертаємо список гравців
    return all_players


# Перевіряємо, чи запущено файл напряму
if __name__ == "__main__":

    # Запускаємо отримання списку гравців
    parse_players()