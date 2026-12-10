import unittest  # Підключаємо бібліотеку тестування
from pathlib import Path  # Робота зі шляхами до файлів
from tempfile import TemporaryDirectory  # Створення тимчасової папки
from unittest.mock import patch  # Тимчасова заміна функцій

import database  # Підключаємо модуль бази даних

# Підключаємо вебзастосунок та його функції
from app import (
    app,
    format_minutes,
    format_date,
    get_comparison_stats,
    CURRENT_SEASON
)


# Клас тестування вебресурсу UA Hoops
class TestUAHoops(unittest.TestCase):

    # Налаштовуємо тестове середовище
    def setUp(self):

        app.config["TESTING"] = True  # Вмикаємо режим тестування

        self.client = app.test_client()  # Створюємо тестового клієнта

    # Тест 1. Перевірка головної сторінки
    def test_home_page(self):

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "UA Hoops",
            response.get_data(as_text=True)
        )

    # Тест 2. Перевірка каталогу гравців
    def test_players_page(self):

        response = self.client.get("/players")

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "Каталог баскетболістів",
            response.get_data(as_text=True)
        )

    # Тест 3. Перевірка пошуку гравця
    def test_player_search(self):

        response = self.client.get(
            "/players",
            query_string={"q": "Балабан"}
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "/player/288",
            response.get_data(as_text=True)
        )

    # Тест 4. Пошук неіснуючого гравця
    def test_unknown_player_search(self):

        response = self.client.get(
            "/players",
            query_string={"q": "НеіснуючийГравець123"}
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "гравців не знайдено",
            response.get_data(as_text=True)
        )

    # Тест 5. Перевірка профілю гравця
    def test_player_profile(self):

        response = self.client.get("/player/288")

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "Балабан",
            response.get_data(as_text=True)
        )

    # Тест 6. Перевірка сторінки новин
    def test_news_page(self):

        response = self.client.get("/news")

        self.assertEqual(response.status_code, 200)

    # Тест 7. Перевірка сторінки порівняння
    def test_compare_page(self):

        response = self.client.get("/compare")

        self.assertEqual(response.status_code, 200)

    # Тест 8. Перевірка Залу слави
    def test_hall_of_fame(self):

        response = self.client.get("/hall-of-fame")

        self.assertEqual(response.status_code, 200)

    # Тест 9. Перевірка неіснуючої сторінки
    def test_not_found(self):

        response = self.client.get("/unknown-page")

        self.assertEqual(response.status_code, 404)

    # Тест 10. Фільтрація за жіночою лігою
    def test_women_league(self):

        response = self.client.get(
            "/players",
            query_string={"league": "Жіноча Вища ліга"}
        )

        self.assertEqual(response.status_code, 200)

        html = response.get_data(as_text=True)

        self.assertIn("/player/288", html)

    # Тест 11. Фільтрація за чоловічою лігою
    def test_men_league(self):

        response = self.client.get(
            "/players",
            query_string={"league": "Чоловіча Суперліга"}
        )

        self.assertEqual(response.status_code, 200)

        html = response.get_data(as_text=True)

        self.assertNotIn("/player/288", html)

    # Тест 12. Перевірка історії кар'єри
    def test_player_career(self):

        response = self.client.get("/player/288")

        self.assertEqual(response.status_code, 200)

        html = response.get_data(as_text=True)

        self.assertIn("Історія кар'єри", html)

        self.assertIn("2025-2026", html)

    # Тест 13. Перевірка ігрової статистики
    def test_player_statistics(self):

        response = self.client.get("/player/288")

        self.assertEqual(response.status_code, 200)

        html = response.get_data(as_text=True)

        self.assertIn("Очки", html)

        self.assertIn("Підбирання", html)

    # Тест 14. Перевірка розширеної статистики
    def test_extended_statistics(self):

        response = self.client.get("/player/288")

        self.assertEqual(response.status_code, 200)

        html = response.get_data(as_text=True)

        self.assertIn("Розширена статистика", html)

    # Тест 15. Перевірка неіснуючого профілю
    def test_unknown_profile(self):

        response = self.client.get("/player/999999")

        self.assertEqual(response.status_code, 404)

    # Тест 16. Пошук гравця малими літерами
    def test_lowercase_search(self):

        response = self.client.get(
            "/players",
            query_string={"q": "балабан"}
        )

        self.assertEqual(response.status_code, 200)

        html = response.get_data(as_text=True)

        self.assertIn("/player/288", html)

    # Тест 17. Перевірка порівняння гравців
    def test_compare_players(self):

        response = self.client.get(
            "/compare",
            query_string={
                "player_a": 344,
                "player_b": 292,
                "season": "2025-2026",
                "league_a": "Жіноча Вища ліга",
                "league_b": "Жіноча Вища ліга"
            }
        )

        self.assertEqual(response.status_code, 200)

        html = response.get_data(as_text=True)

        self.assertIn("Кукурудза", html)

        self.assertIn("Бобанич", html)

    # Тест 18. Перевірка цілісності бази даних
    def test_database_integrity(self):

        conn = database.get_db_connection()

        try:

            result = conn.execute(
                "PRAGMA integrity_check"
            ).fetchone()

        finally:

            conn.close()

        self.assertEqual(result[0], "ok")

    # Тест 19. Перевірка зовнішніх ключів
    def test_foreign_keys(self):

        conn = database.get_db_connection()

        try:

            errors = conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

        finally:

            conn.close()

        self.assertEqual(len(errors), 0)


# Клас додаткового тестування вебзастосунку
class TestExtraUAHoops(unittest.TestCase):

    # Створюємо окреме середовище для кожного тесту
    def setUp(self):

        # Створюємо тимчасову папку
        folder = TemporaryDirectory()

        # Видаляємо папку після завершення тесту
        self.addCleanup(folder.cleanup)

        # Змінюємо шлях до бази даних на тимчасовий
        db_patch = patch.object(
            database,
            "DB_PATH",
            Path(folder.name) / "test.db"
        )

        # Активуємо заміну шляху
        db_patch.start()

        # Відновлюємо основний шлях після тестування
        self.addCleanup(db_patch.stop)

        # Створюємо тестову базу даних
        database.init_db()

        # Вмикаємо режим тестування
        app.config["TESTING"] = True

        # Створюємо тестового клієнта
        self.client = app.test_client()

        # Підключаємося до тестової бази
        conn = database.get_db_connection()

        try:

            # Додаємо тестових баскетболістів
            conn.executemany("""
                INSERT INTO players (
                    id,
                    full_name,
                    gender
                )
                VALUES (?, ?, ?)
            """, [
                (1, "Тестовий Гравець", "Чоловіча"),
                (2, "Тестова Гравчиня", "Жіноча"),
                (3, "Другий Гравець", "Чоловіча")
            ])

            # Додаємо команди різних чемпіонатів
            conn.executemany("""
                INSERT INTO clubs (
                    id,
                    name,
                    league
                )
                VALUES (?, ?, ?)
            """, [
                (1, "Команда А", "Чоловіча Суперліга"),
                (2, "Команда Б", "Жіноча Вища ліга"),
                (3, "Команда В", "Чоловіча Суперліга"),
                (4, "Команда А", "Чоловіча Вища ліга"),
                (5, "Команда Г", "Не вказано")
            ])

            # Додаємо записи історії кар'єри
            conn.executemany("""
                INSERT INTO career (
                    id,
                    player_id,
                    club_id,
                    season
                )
                VALUES (?, ?, ?, ?)
            """, [
                (1, 1, 1, CURRENT_SEASON),
                (2, 2, 2, CURRENT_SEASON),
                (3, 1, 3, CURRENT_SEASON),
                (4, 3, 4, CURRENT_SEASON),
                (5, 3, 5, CURRENT_SEASON)
            ])

            # Додаємо ігрову статистику
            conn.executemany("""
                INSERT INTO statistics (
                    career_id,
                    games,
                    points,
                    minutes
                )
                VALUES (?, ?, ?, ?)
            """, [
                (1, 2, 10, 20),
                (2, 4, 12, 25),
                (3, 3, 20, 30),
                (4, None, None, None),
                (5, 1, 5, 10)
            ])

            # Додаємо тестовий запис до Залу слави
            conn.execute("""
                INSERT INTO hall_of_fame (
                    category,
                    title,
                    year
                )
                VALUES (?, ?, ?)
            """, (
                "Гравці",
                "Тестова легенда",
                2020
            ))

            # Зберігаємо зміни
            conn.commit()

        finally:

            # Закриваємо підключення до бази
            conn.close()

    # Допоміжна функція отримання даних HTML-шаблону
    def page_data(self, url, params):

        # Замінюємо відображення HTML-сторінки
        with patch(
            "app.render_template",
            return_value="OK"
        ) as render:

            # Надсилаємо запит до застосунку
            response = self.client.get(
                url,
                query_string=params
            )

            # Перевіряємо успішність відповіді
            self.assertEqual(response.status_code, 200)

            # Повертаємо дані, передані шаблону
            return render.call_args.kwargs

    # Тест 20. Перевірка створення таблиць бази даних
    def test_create_database(self):

        # Повторно запускаємо створення таблиць
        database.init_db()

        conn = database.get_db_connection()

        try:

            # Отримуємо список таблиць
            rows = conn.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
            """).fetchall()

        finally:

            conn.close()

        # Формуємо множину назв таблиць
        names = {row["name"] for row in rows}

        # Вказуємо основні таблиці проєкту
        expected_tables = {
            "players",
            "clubs",
            "career",
            "statistics",
            "achievements",
            "news",
            "hall_of_fame"
        }

        # Перевіряємо наявність усіх таблиць
        self.assertTrue(
            expected_tables.issubset(names)
        )

    # Тест 21. Перевірка форматування ігрового часу
    def test_minutes(self):

        # Перевіряємо перетворення десяткового числа
        self.assertEqual(
            format_minutes(24.5),
            "24:30"
        )

        # Перевіряємо відсутнє значення
        self.assertEqual(
            format_minutes(None),
            "—"
        )

        # Перевіряємо нульовий ігровий час
        self.assertEqual(
            format_minutes(0),
            "00:00"
        )

    # Тест 22. Фільтрація за чоловічою командою
    def test_men_club(self):

        data = self.page_data(
            "/players",
            {"club": "Команда А|men"}
        )

        # Отримуємо ID знайдених гравців
        player_ids = {
            player["id"]
            for player in data["players"]
        }

        # Перевіряємо правильність результатів
        self.assertEqual(
            player_ids,
            {1, 3}
        )

    # Тест 23. Фільтрація за жіночою командою
    def test_women_club(self):

        data = self.page_data(
            "/players",
            {"club": "Команда Б|women"}
        )

        # Отримуємо ID знайдених гравців
        player_ids = [
            player["id"]
            for player in data["players"]
        ]

        # Перевіряємо правильність результатів
        self.assertEqual(
            player_ids,
            [2]
        )

    # Тест 24. Перевірка неправильних фільтрів
    def test_invalid_filters(self):

        data = self.page_data(
            "/players",
            {
                "league": "Невідома",
                "club": "Невідома"
            }
        )

        # Перевіряємо скидання неправильної ліги
        self.assertEqual(
            data["selected_league"],
            ""
        )

        # Перевіряємо скидання неправильної команди
        self.assertEqual(
            data["selected_club"],
            ""
        )

    # Тест 25. Порівняння гравця із самим собою
    def test_same_player(self):

        data = self.page_data(
            "/compare",
            {
                "player_a": 1,
                "player_b": 1,
                "season": CURRENT_SEASON
            }
        )

        # Перевіряємо повідомлення про помилку
        self.assertIn(
            "двох різних",
            data["message"]
        )

    # Тест 26. Відсутність статистики за сезон
    def test_missing_season(self):

        data = self.page_data(
            "/compare",
            {
                "player_a": 1,
                "player_b": 2,
                "season": "1900-1901"
            }
        )

        # Перевіряємо повідомлення про відсутність даних
        self.assertIn(
            "не мають статистики",
            data["message"]
        )

    # Тест 27. Порівняння гравців різних чемпіонатів
    def test_different_leagues(self):

        data = self.page_data(
            "/compare",
            {
                "player_a": 1,
                "player_b": 2,
                "season": CURRENT_SEASON,
                "league_a": "Чоловіча Суперліга",
                "league_b": "Жіноча Вища ліга"
            }
        )

        # Перевіряємо наявність попередження
        self.assertIn(
            "різних чемпіонатах",
            data["warning"]
        )

    # Тест 28. Порівняння з невідомим чемпіонатом
    def test_unknown_league(self):

        data = self.page_data(
            "/compare",
            {
                "player_a": 1,
                "player_b": 3,
                "season": CURRENT_SEASON,
                "league_a": "Чоловіча Суперліга",
                "league_b": "Не вказано"
            }
        )

        # Перевіряємо наявність попередження
        self.assertIn(
            "Не вдалося визначити",
            data["warning"]
        )

    # Тест 29. Фільтрація записів Залу слави
    def test_hall_category(self):

        data = self.page_data(
            "/hall-of-fame",
            {"category": "Гравці"}
        )

        # Перевіряємо кількість результатів
        self.assertEqual(
            len(data["records"]),
            1
        )

        # Перевіряємо назву знайденого запису
        self.assertEqual(
            data["records"][0]["title"],
            "Тестова легенда"
        )

    # Тест 30. Розрахунок середньозваженої статистики
    def test_weighted_statistics(self):

        conn = database.get_db_connection()

        try:

            # Отримуємо статистику гравця за дві команди
            result = get_comparison_stats(
                conn,
                1,
                CURRENT_SEASON,
                "Чоловіча Суперліга"
            )

            # Перевіряємо загальну кількість матчів
            self.assertEqual(
                result["games"],
                5
            )

            # Перевіряємо середню кількість очок
            # Формула: (2 * 10 + 3 * 20) / 5 = 16
            self.assertEqual(
                result["points"],
                16
            )

            # Перевіряємо відсутні показники передач
            self.assertIsNone(
                result["assists"]
            )

            # Отримуємо неповну статистику
            missing = get_comparison_stats(
                conn,
                3,
                CURRENT_SEASON,
                "Чоловіча Вища ліга"
            )

            # Перевіряємо відсутню кількість матчів
            self.assertIsNone(
                missing["games"]
            )

            # Отримуємо статистику неіснуючого гравця
            unknown = get_comparison_stats(
                conn,
                999,
                CURRENT_SEASON,
                "Чоловіча Суперліга"
            )

            # Перевіряємо відсутність результату
            self.assertIsNone(unknown)

        finally:

            # Закриваємо підключення
            conn.close()


# Клас тестування форматування дат
class TestDateFormatting(unittest.TestCase):

    # Тест 31. Правильне форматування дати
    def test_valid_date(self):

        # Перевіряємо перетворення дати
        self.assertEqual(
            format_date("2026-12-09"),
            "09.12.2026"
        )

    # Тест 32. Перевірка відсутньої дати
    def test_empty_date(self):

        # Перевіряємо значення None
        self.assertEqual(
            format_date(None),
            "—"
        )

        # Перевіряємо порожній рядок
        self.assertEqual(
            format_date(""),
            "—"
        )

    # Тест 33. Перевірка неправильного формату дати
    def test_invalid_date(self):

        # Перевіряємо обробку некоректної дати
        self.assertEqual(
            format_date("Невідома дата"),
            "Невідома дата"
        )


# Перевіряємо, чи запущено файл безпосередньо
if __name__ == "__main__":

    # Запускаємо всі тести
    unittest.main()