import unittest  # Бібліотека для тестування
import json  # Робота з JSON
import requests  # HTTP-запити
import sys  # Робота з Python
from pathlib import Path  # Робота зі шляхами
from tempfile import TemporaryDirectory  # Тимчасова папка
from unittest.mock import patch, Mock, call  # Імітація роботи функцій
from bs4 import BeautifulSoup  # Обробка HTML

# Підключаємо модулі проєкту
import database
import scraper
import scraper_career
import scraper_stats
import scraper_news
import parse_players
import scheduler


# Клас тестування парсерів
class TestScrapers(unittest.TestCase):

    # Створюємо окреме середовище для кожного тесту
    def setUp(self):

        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)

        self.folder = Path(folder.name)

        # Використовуємо тимчасову базу даних
        db_patch = patch.object(
            database, "DB_PATH", self.folder / "test.db"
        )

        db_patch.start()
        self.addCleanup(db_patch.stop)

        # Прибираємо затримки між запитами
        sleep_patch = patch("time.sleep")
        sleep_patch.start()
        self.addCleanup(sleep_patch.stop)

        # Забороняємо справжні запити до ФБУ під час тестування
        request_patch = patch(
            "requests.get",
            side_effect=AssertionError("Неочікуваний HTTP-запит")
        )
        request_patch.start()
        self.addCleanup(request_patch.stop)

        # Створюємо тестову базу
        database.init_db()

        # Формуємо тестові дані гравця
        self.player = {
            "fbu_id": "123",
            "full_name": "Тестовий Гравець",
            "gender": "Чоловіча",
            "club": "Тестова команда",
            "league": "Чоловіча Суперліга",
            "league_id": 224,
            "season": "2026-2027",
            "season_id": "133338",
            "source_url": (
                "https://fbu.ua/statistics/"
                "league-224/player-123?season_id=133338"
            )
        }

        # Формуємо характеристики гравця
        self.profile = {
            "birth_date": "01.01.2000",
            "height": 190,
            "weight": 80,
            "position": "Захисник",
            "photo_url": None
        }

        # Створюємо тестовий JSON-файл
        self.players_file = self.folder / "players.json"

        self.players_file.write_text(
            json.dumps([self.player], ensure_ascii=False),
            encoding="utf-8"
        )

    # Допоміжна функція для отримання даних із бази
    def query(self, sql, params=()):

        conn = database.get_db_connection()
        rows = conn.execute(sql, params).fetchall()
        conn.close()

        return rows

    # Створюємо імітацію відповіді сервера
    def make_response(self, html):

        response = Mock()
        response.text = html
        response.content = (
            '<meta charset="UTF-8">' + html
        ).encode("utf-8")

        return response

    # Допоміжна функція додавання гравця
    def add_player(self):

        with patch.object(scraper, "PLAYERS_FILE", self.players_file):
            with patch.object(
                scraper,
                "get_player_profile",
                return_value=self.profile
            ):
                scraper.update_players()

        return self.query("SELECT id FROM players")[0]["id"]

    # Створюємо тестовий запис кар'єри
    def career_record(self):

        return {
            "season": "2026-2027",
            "team": "Тестова команда",
            "league": "Чоловіча Суперліга",
            "games": 5,
            "minutes": 25.5,
            "points": 15,
            "rebounds": 4,
            "assists": 3,
            "steals": 1,
            "blocks": 0.5,
            "turnovers": 2,
            "fg_percent": 50,
            "three_percent": 40,
            "ft_percent": 80,
            "efficiency": 17
        }

    # Формуємо тестову HTML-таблицю статистики
    def statistics_html(self):

        values = [
            "5", "25:30", "3/6", "50",
            "2/5", "40", "4/5", "80",
            "1", "3", "4", "3", "0",
            "2", "1", "0.5", "17", "0", "15"
        ]

        cells = "".join(
            f"<td>{value}</td>" for value in values
        )

        return f"""
            <div class="mbt-holder">
                <div class="mbt-holder-headline">
                    <span class="mbt-text">
                        Підсумок статистики - Тестова команда
                    </span>
                </div>
                <table class="mbt-table">
                    <tr class="row1">{cells}</tr>
                </table>
            </div>
        """

    # Формуємо тестову новину
    def news_html(self):

        return """
            <div class="item_news_one">
                <a class="title" href="/news/test">
                    Тестова новина
                </a>
                <span class="date">09.12.2026</span>
                <div class="short_text">Опис новини</div>
                <div class="img_block">
                    <img src="/images/test.jpg">
                </div>
            </div>
        """

    # Тест 1. Отримання ID гравця
    def test_get_fbu_id(self):

        self.assertEqual(
            scraper.get_fbu_id(self.player["source_url"]),
            "123"
        )

        self.assertIsNone(scraper.get_fbu_id(""))
        self.assertIsNone(scraper.get_fbu_id("wrong-url"))

    # Тест 2. Нормалізація тексту
    def test_normalize(self):

        self.assertEqual(
            scraper.normalize("  ТЕСТОВА   КОМАНДА "),
            "тестова команда"
        )

        self.assertEqual(
            scraper_career.normalize("КIВС-СКІФ"),
            scraper_career.normalize("КІВС-СКІФ")
        )

        self.assertEqual(
            scraper_stats.normalize(" ТЕСТОВА  КОМАНДА "),
            "тестова команда"
        )

    # Тест 3. Завантаження профілю
    def test_player_profile(self):

        html = """
            <div class="mbt-headline">
                <span class="mbt-text">Тестовий Гравець</span>
            </div>
            <div class="mbt-player-photo">
                <img src="/test.jpg">
            </div>
            <div class="mbt-player-info">
                Дата народження: 01.01.2000
                Зріст: 190
                Вага: 80
                Позиція: Захисник
            </div>
        """

        with patch(
            "scraper.requests.get",
            return_value=self.make_response(html)
        ):
            result = scraper.get_player_profile(self.player)

        self.assertEqual(result["height"], 190)
        self.assertEqual(result["weight"], 80)
        self.assertEqual(result["position"], "Захисник")
        self.assertEqual(result["birth_date"], "01.01.2000")
        self.assertIsNotNone(result["photo_url"])

    # Тест 4. Відсутність характеристик профілю
    def test_missing_profile_data(self):

        html = """
            <div class="mbt-headline">
                <span class="mbt-text">Гравець</span>
            </div>
        """

        with patch(
            "scraper.requests.get",
            return_value=self.make_response(html)
        ):
            result = scraper.get_player_profile(self.player)

        self.assertIsNone(result["height"])
        self.assertIsNone(result["weight"])
        self.assertIsNone(result["position"])

        # Перевіряємо відсутність самого профілю
        with patch(
            "scraper.requests.get",
            return_value=self.make_response("<html></html>")
        ):
            with self.assertRaises(ValueError):
                scraper.get_player_profile(self.player)

    # Тест 5. Додавання нового гравця
    def test_add_player(self):

        self.add_player()

        players = self.query("SELECT * FROM players")

        self.assertEqual(len(players), 1)
        self.assertEqual(players[0]["height"], 190)

        self.assertEqual(
            len(self.query("SELECT * FROM career")), 1
        )

    # Тест 6. Захист від дублікатів
    def test_duplicate_player(self):

        self.add_player()
        self.add_player()

        self.assertEqual(
            len(self.query("SELECT * FROM players")), 1
        )

        self.assertEqual(
            len(self.query("SELECT * FROM career")), 1
        )

    # Тест 7. Оновлення характеристик
    def test_update_player(self):

        self.add_player()

        self.profile["height"] = 195

        self.add_player()

        players = self.query("SELECT * FROM players")

        self.assertEqual(players[0]["height"], 195)
        self.assertEqual(len(players), 1)

    # Тест 8. Перетворення числових значень
    def test_number(self):

        self.assertEqual(scraper_career.number("12,5"), 12.5)
        self.assertEqual(scraper_career.number("10"), 10)
        self.assertIsNone(scraper_career.number(""))
        self.assertIsNone(scraper_career.number("-"))

    # Тест 9. Перетворення ігрового часу
    def test_minutes(self):

        self.assertEqual(
            scraper_career.get_minutes("25:30"), 25.5
        )

        self.assertIsNone(scraper_career.get_minutes(""))

    # Тест 10. Уточнення назв чемпіонатів
    def test_normalize_league(self):

        self.assertEqual(
            scraper_career.normalize_league("Суперліга", "224"),
            "Чоловіча Суперліга"
        )

        self.assertEqual(
            scraper_career.normalize_league("Вища ліга", "10843"),
            "Жіноча Вища ліга"
        )

    # Тест 11. Розрахунок відсотка кидків
    def test_fg_percent(self):

        self.assertEqual(
            scraper_career.get_fg_percent("3/6", "2/4"), 50
        )

        self.assertIsNone(
            scraper_career.get_fg_percent("0/0", "0/0")
        )

        self.assertIsNone(
            scraper_career.get_fg_percent("", "")
        )

    # Тест 12. Обробка об'єднаних заголовків таблиці
    def test_table_headers(self):

        html = """
            <table>
                <tr>
                    <th rowspan="2">Сезон</th>
                    <th colspan="2">2</th>
                </tr>
                <tr>
                    <th>з/к</th>
                    <th>%</th>
                </tr>
                <tr>
                    <td>2026-2027</td>
                    <td>3/6</td>
                    <td>50</td>
                </tr>
            </table>
        """

        soup = BeautifulSoup(html, "html.parser")

        headers = scraper_career.get_headers(soup.table)

        self.assertEqual(
            headers, ["сезон", "2 з/к", "2 %"]
        )

    # Тест 13. Завантаження історії кар'єри
    def test_load_career(self):

        html = """
            <div id="test-career-club-competitions-container">
                <div class="mbt-holder">
                    <div class="mbt-holder-headline">
                        <span class="mbt-text">Суперліга</span>
                    </div>
                    <table>
                        <tr>
                            <th>Сезон</th>
                            <th>Команда</th>
                            <th>Ігри</th>
                            <th>Хв</th>
                            <th>О</th>
                        </tr>
                        <tr class="row1">
                            <td>2026-2027</td>
                            <td>Тестова команда</td>
                            <td>5</td>
                            <td>25:30</td>
                            <td>15</td>
                        </tr>
                    </table>
                </div>
            </div>
        """

        with patch(
            "scraper_career.requests.get",
            return_value=self.make_response(html)
        ):
            records = scraper_career.load_career(
                self.player["source_url"]
            )

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["points"], 15)
        self.assertEqual(records[0]["games"], 5)

    # Тест 14. Некоректне посилання на кар'єру
    def test_invalid_career_url(self):

        self.assertEqual(
            scraper_career.load_career("wrong-url"), []
        )

    # Тест 15. Збереження статистики
    def test_save_statistics(self):

        player_id = self.add_player()

        conn = database.get_db_connection()

        try:
            scraper_career.save_record(
                conn, player_id, self.career_record()
            )
            conn.commit()
        finally:
            conn.close()

        result = self.query("SELECT * FROM statistics")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["points"], 15)

    # Тест 16. Оновлення статистики без дублювання
    def test_update_statistics(self):

        player_id = self.add_player()
        record = self.career_record()

        conn = database.get_db_connection()

        try:
            scraper_career.save_record(conn, player_id, record)

            record["points"] = 20
            record["assists"] = None

            scraper_career.save_record(conn, player_id, record)

            conn.commit()
        finally:
            conn.close()

        result = self.query("SELECT * FROM statistics")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["points"], 20)
        self.assertEqual(result[0]["assists"], 3)

    # Тест 17. Завантаження статистики поточного сезону
    def test_current_statistics(self):

        self.add_player()

        with patch(
            "scraper_stats.requests.get",
            return_value=self.make_response(self.statistics_html())
        ):
            scraper_stats.update_statistics()

        result = self.query("SELECT * FROM statistics")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["games"], 5)
        self.assertEqual(result[0]["points"], 15)
        self.assertEqual(result[0]["minutes"], 25.5)

    # Тест 18. Завантаження новини
    def test_add_news(self):

        with patch(
            "scraper_news.requests.get",
            return_value=self.make_response(self.news_html())
        ):
            scraper_news.scrape_news()

        news = self.query("SELECT * FROM news")

        self.assertEqual(len(news), 1)
        self.assertEqual(news[0]["title"], "Тестова новина")
        self.assertEqual(news[0]["publication_date"], "2026-12-09")

    # Тест 19. Захист новин від дублювання
    def test_duplicate_news(self):

        with patch(
            "scraper_news.requests.get",
            return_value=self.make_response(self.news_html())
        ):
            scraper_news.scrape_news()
            scraper_news.scrape_news()

        self.assertEqual(
            len(self.query("SELECT * FROM news")), 1
        )

    # Тест 20. Некоректна дата новини
    def test_invalid_news_date(self):

        html = self.news_html().replace("09.12.2026", "wrong")

        with patch(
            "scraper_news.requests.get",
            return_value=self.make_response(html)
        ):
            scraper_news.scrape_news()

        self.assertEqual(
            len(self.query("SELECT * FROM news")), 0
        )

    # Тест 21. Помилка мережі
    def test_network_error(self):

        with patch(
            "scraper_news.requests.get",
            side_effect=requests.ConnectionError("Помилка мережі")
        ):
            with self.assertRaises(requests.ConnectionError):
                scraper_news.scrape_news()

    # Тест 22. Отримання списку гравців
    def test_parse_players(self):

        html = """
            <select id="players-filter-team">
                <option value="1">Тестова команда</option>
            </select>

            <a player_id="123" season_id="133338">
                Тестовий Гравець (Тестова команда)
            </a>

            <a player_id="123" season_id="133338">
                Тестовий Гравець (Тестова команда)
            </a>
        """

        leagues = {
            224: (133338, "Чоловіча Суперліга", "Чоловіча")
        }

        with patch.object(parse_players, "DATA_DIR", self.folder):
            with patch.object(parse_players, "LEAGUES", leagues):
                with patch(
                    "parse_players.requests.get",
                    return_value=self.make_response(html)
                ):
                    parse_players.parse_players()

        players = json.loads(
            self.players_file.read_text(encoding="utf-8")
        )

        self.assertEqual(len(players), 1)
        self.assertEqual(players[0]["fbu_id"], "123")

    # Тест 23. Збереження старого JSON при помилці
    def test_preserve_json(self):

        old_data = self.players_file.read_text(encoding="utf-8")

        with patch.object(parse_players, "DATA_DIR", self.folder):
            with patch(
                "parse_players.requests.get",
                side_effect=requests.ConnectionError("Помилка")
            ):
                with self.assertRaises(RuntimeError):
                    parse_players.parse_players()

        self.assertEqual(
            self.players_file.read_text(encoding="utf-8"),
            old_data
        )

    # Тест 24. Повне оновлення кар'єри
    def test_full_career_update(self):

        self.add_player()

        with patch(
            "scraper_career.load_career",
            return_value=[self.career_record()]
        ):
            scraper_career.update_career()

        result = self.query("SELECT * FROM statistics")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["points"], 15)

    # Тест 25. Відсутність даних кар'єри
    def test_empty_career_update(self):

        self.add_player()

        with patch(
            "scraper_career.load_career",
            return_value=[]
        ):
            scraper_career.update_career()

        self.assertEqual(
            len(self.query("SELECT * FROM statistics")), 0
        )

    # Тест 26. Помилка завантаження кар'єри
    def test_career_network_error(self):

        self.add_player()

        with patch(
            "scraper_career.load_career",
            side_effect=requests.ConnectionError("Помилка мережі")
        ):
            with self.assertRaises(RuntimeError):
                scraper_career.update_career()

    # Тест 27. Обмеження запитів до API
    def test_career_api_limit(self):

        self.add_player()

        response = requests.Response()
        response.status_code = 429

        error = requests.HTTPError(
            "Забагато запитів",
            response=response
        )

        with patch(
            "scraper_career.load_career",
            side_effect=error
        ):
            with self.assertRaises(RuntimeError):
                scraper_career.update_career()

    # Тест 28. Помилка статистичних даних
    def test_career_data_error(self):

        self.add_player()

        with patch(
            "scraper_career.load_career",
            side_effect=ValueError("Некоректні дані")
        ):
            with self.assertRaises(RuntimeError):
                scraper_career.update_career()

    # Тест 29. Додавання нового клубу в історію кар'єри
    def test_new_career_club(self):

        player_id = self.add_player()

        record = self.career_record()
        record["team"] = "Попередня команда"
        record["season"] = "2025-2026"

        conn = database.get_db_connection()

        try:
            result = scraper_career.save_record(
                conn, player_id, record
            )
            conn.commit()
        finally:
            conn.close()

        self.assertEqual(result, 1)

        self.assertEqual(
            len(self.query("SELECT * FROM clubs")), 2
        )

        self.assertEqual(
            len(self.query("SELECT * FROM career")), 2
        )

    # Тест 30. Відсутність контейнера історії
    def test_missing_career_container(self):

        with patch(
            "scraper_career.requests.get",
            return_value=self.make_response("<html></html>")
        ):
            result = scraper_career.load_career(
                self.player["source_url"]
            )

        self.assertEqual(result, [])

    # Тест 31. Відсутність заголовків таблиці
    def test_empty_table_headers(self):

        soup = BeautifulSoup(
            "<table><tr><td>10</td></tr></table>",
            "html.parser"
        )

        self.assertEqual(
            scraper_career.get_headers(soup.table), []
        )

    # Тест 32. Додаткові назви чемпіонатів
    def test_extra_league_names(self):

        self.assertEqual(
            scraper_career.normalize_league(
                "Суперліга жінки", "32079"
            ),
            "Жіноча Суперліга"
        )

        self.assertEqual(
            scraper_career.normalize_league(
                "Суперліга чоловіки", "224"
            ),
            "Чоловіча Суперліга"
        )

        self.assertEqual(
            scraper_career.normalize_league(
                "Молодіжна ліга", "224"
            ),
            "Молодіжна ліга"
        )

    # Тест 33. Неповні дані про кидки
    def test_incomplete_shots(self):

        self.assertIsNone(
            scraper_career.get_fg_percent("-/5", "2/4")
        )

    # Тест 34. Відсутні числові показники
    def test_stats_empty_numbers(self):

        self.assertIsNone(scraper_stats.number(""))
        self.assertIsNone(scraper_stats.number("-"))
        self.assertIsNone(scraper_stats.number("—"))

        self.assertEqual(
            scraper_stats.number("12,5"), 12.5
        )

    # Тест 35. Помилка завантаження поточної статистики
    def test_statistics_network_error(self):

        self.add_player()

        with patch(
            "scraper_stats.requests.get",
            side_effect=requests.ConnectionError("Помилка")
        ):
            scraper_stats.update_statistics()

        self.assertEqual(
            len(self.query("SELECT * FROM statistics")), 0
        )

    # Тест 36. Некоректна структура новини
    def test_invalid_news_structure(self):

        html = """
            <div class="item_news_one">
                <span class="date">09.12.2026</span>
            </div>

            <div class="item_news_one">
                <a class="title">Новина без посилання</a>
                <span class="date">09.12.2026</span>
            </div>
        """

        with patch(
            "scraper_news.requests.get",
            return_value=self.make_response(html)
        ):
            scraper_news.scrape_news()

        self.assertEqual(
            len(self.query("SELECT * FROM news")), 0
        )

    # Тест 37. Новина без необов'язкових даних
    def test_news_without_optional_data(self):

        html = """
            <div class="item_news_one">
                <a class="title" href="/news/test">
                    Тестова новина
                </a>
                <span class="date">09.12.2026</span>
            </div>
        """

        with patch(
            "scraper_news.requests.get",
            return_value=self.make_response(html)
        ):
            scraper_news.scrape_news()

        news = self.query("SELECT * FROM news")

        self.assertEqual(len(news), 1)
        self.assertEqual(news[0]["summary"], "")
        self.assertIsNone(news[0]["image_url"])


# Клас тестування автоматичного оновлення
class TestScheduler(unittest.TestCase):

    # Тест 38. Автоматичне оновлення новин
    def test_update_news(self):

        with patch("scheduler.run_script") as run:

            scheduler.update_news()

            run.assert_called_once_with("scraper_news.py")

    # Тест 39. Автоматичне оновлення статистики
    def test_update_statistics(self):

        with patch("scheduler.run_script") as run:

            scheduler.update_statistics()

            self.assertEqual(
                run.call_args_list,
                [
                    call("scraper_career.py"),
                    call("scraper_stats.py")
                ]
            )

    # Тест 40. Автоматичне оновлення каталогу
    def test_update_catalog(self):

        with patch("scheduler.run_script") as run:

            scheduler.update_catalog()

            self.assertEqual(
                run.call_args_list,
                [
                    call("parse_players.py"),
                    call("scraper.py"),
                    call("scraper_career.py"),
                    call("scraper_stats.py")
                ]
            )

    # Тест 41. Помилка оновлення каталогу
    def test_scheduler_error(self):

        with patch(
            "scheduler.run_script",
            side_effect=RuntimeError("Помилка оновлення")
        ) as run:

            scheduler.update_catalog()

            run.assert_called_once_with("parse_players.py")

    # Тест 42. Запуск Python-файлу
    def test_run_script(self):

        with patch("scheduler.subprocess.run") as run:

            scheduler.run_script("scraper_news.py")

            run.assert_called_once_with(
                [
                    sys.executable,
                    str(scheduler.BASE_DIR / "scraper_news.py")
                ],
                cwd=str(scheduler.BASE_DIR),
                check=True
            )

    # Тест 43. Помилка автоматичного оновлення новин
    def test_news_scheduler_error(self):

        with patch(
            "scheduler.run_script",
            side_effect=RuntimeError("Помилка новин")
        ) as run:

            scheduler.update_news()

            run.assert_called_once_with("scraper_news.py")

    # Тест 44. Помилка автоматичного оновлення статистики
    def test_statistics_scheduler_error(self):

        with patch(
            "scheduler.run_script",
            side_effect=RuntimeError("Помилка статистики")
        ) as run:

            scheduler.update_statistics()

            run.assert_called_once_with("scraper_career.py")


# Запускаємо тестування при запуску файлу
if __name__ == "__main__":
    unittest.main()