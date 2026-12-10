from flask import Flask, render_template, request  # Підключаємо Flask
from database import get_db_connection  # Підключаємо базу даних

app = Flask(__name__)  # Створюємо вебзастосунок

CURRENT_SEASON = "2026-2027"  # Встановлюємо поточний сезон

# Визначаємо основні чемпіонати
MAIN_LEAGUES = [
    "Чоловіча Суперліга",
    "Чоловіча Вища ліга",
    "Жіноча Суперліга",
    "Жіноча Вища ліга"
]


# Функція форматування ігрового часу
def format_minutes(value):

    if value is None:  # Перевіряємо наявність даних
        return "—"  # Повертаємо прочерк

    total_seconds = round(float(value) * 60)  # Перетворюємо час на секунди
    minutes = total_seconds // 60  # Отримуємо хвилини
    seconds = total_seconds % 60  # Отримуємо секунди

    return f"{minutes:02d}:{seconds:02d}"  # Повертаємо формат хв:сек


# Реєструємо фільтр для HTML-шаблонів
app.jinja_env.filters["format_minutes"] = format_minutes
# Функція форматування дати публікації новини
def format_date(value):

    # Перевіряємо наявність дати
    if not value:
        return "—"

    # Підключаємо бібліотеку для роботи з датами
    from datetime import datetime

    try:

        # Перетворюємо текст на дату
        date = datetime.strptime(str(value)[:10], "%Y-%m-%d")

        # Повертаємо дату у звичному форматі
        return date.strftime("%d.%m.%Y")

    except ValueError:

        # Якщо формат невідомий, залишаємо початкове значення
        return value


# Реєструємо фільтр форматування дати для HTML-шаблонів
app.jinja_env.filters["format_date"] = format_date


# Маршрут головної сторінки
@app.route("/")
def index():

    # Підключаємося до бази даних
    conn = get_db_connection()

    # Отримуємо три найновіші новини
    news = conn.execute("""
        SELECT *
        FROM news
        ORDER BY publication_date DESC, id DESC
        LIMIT 3
    """).fetchall()

    # Закриваємо підключення до бази даних
    conn.close()

    # Передаємо новини у шаблон головної сторінки
    return render_template("index.html", news=news)

# Сторінка каталогу баскетболістів
@app.route("/players")
def players():

    search = request.args.get("q", "").strip()  # Отримуємо пошуковий текст
    league = request.args.get("league", "")  # Отримуємо вибрану лігу
    club = request.args.get("club", "")  # Отримуємо вибрану команду

    conn = get_db_connection()  # Підключаємося до бази даних

    # Отримуємо ліги поточного сезону
    leagues = conn.execute("""
        SELECT DISTINCT clubs.league
        FROM clubs
        JOIN career ON clubs.id = career.club_id
        WHERE career.season = ?
        AND clubs.league IN (?, ?, ?, ?)
        ORDER BY clubs.league
    """, [CURRENT_SEASON] + MAIN_LEAGUES).fetchall()

    # Перевіряємо правильність вибраної ліги
    if league not in [item["league"] for item in leagues]:
        league = ""  # Скидаємо неправильне значення

    # Формуємо запит для отримання команд
    clubs_query = """
        SELECT DISTINCT clubs.name, clubs.league
        FROM clubs
        JOIN career ON clubs.id = career.club_id
        WHERE career.season = ?
        AND clubs.league IN (?, ?, ?, ?)
    """

    # Створюємо параметри запиту
    clubs_params = [CURRENT_SEASON] + MAIN_LEAGUES

    # Перевіряємо, чи вибрано конкретну лігу
    if league:
        clubs_query += " AND clubs.league = ?"  # Фільтруємо команди
        clubs_params.append(league)  # Додаємо параметр

    clubs_query += " ORDER BY clubs.name"  # Сортуємо команди

    # Отримуємо команди з бази даних
    club_rows = conn.execute(
        clubs_query, clubs_params
    ).fetchall()

    clubs = []  # Створюємо список команд

    # Перебираємо отримані команди
    for item in club_rows:

        # Визначаємо тип команди за назвою чемпіонату
        if item["league"].startswith("Чоловіча"):
            gender = "men"  # Чоловіча команда
        else:
            gender = "women"  # Жіноча команда

        # Формуємо значення для фільтрації
        value = item["name"] + "|" + gender

        # Перевіряємо, чи команда вже є у списку
        if value not in [team["value"] for team in clubs]:

            # Додаємо команду до списку
            clubs.append({
                "name": item["name"],  # Назва команди
                "gender": gender,  # Тип команди
                "value": value  # Значення для фільтрації
            })

    # Перевіряємо правильність вибраної команди
    if club not in [item["value"] for item in clubs]:
        club = ""  # Скидаємо недоступну команду

    # Формуємо запит для отримання гравців
    query = """
        SELECT DISTINCT players.*
        FROM players
        JOIN career ON players.id = career.player_id
        JOIN clubs ON career.club_id = clubs.id
        WHERE career.season = ?
        AND clubs.league IN (?, ?, ?, ?)
    """

    # Створюємо список параметрів
    params = [CURRENT_SEASON] + MAIN_LEAGUES

    # Створюємо додаткові умови фільтрації
    filters = ""  # Початковий порожній рядок
    filter_params = []  # Параметри фільтрації

    # Фільтруємо гравців за лігою
    if league:

        filters += " AND clubs.league = ?"  # Додаємо умову
        filter_params.append(league)  # Додаємо назву ліги

    # Фільтруємо гравців за командою
    if club:

        # Розділяємо назву команди та її тип
        team_name, gender = club.rsplit("|", 1)

        filters += " AND clubs.name = ?"  # Фільтруємо за назвою
        filter_params.append(team_name)  # Додаємо назву команди

        # Перевіряємо тип команди
        if gender == "men":

            # Залишаємо чоловічі чемпіонати
            filters += """
                AND clubs.league IN (
                    'Чоловіча Суперліга',
                    'Чоловіча Вища ліга'
                )
            """

        else:

            # Залишаємо жіночі чемпіонати
            filters += """
                AND clubs.league IN (
                    'Жіноча Суперліга',
                    'Жіноча Вища ліга'
                )
            """

    query += filters  # Додаємо умови фільтрації
    params += filter_params  # Додаємо параметри фільтрації

    query += " ORDER BY players.full_name"  # Сортуємо гравців

    # Отримуємо знайдених баскетболістів
    rows = conn.execute(query, params).fetchall()

    players_list = []  # Створюємо список результатів

    # Перебираємо знайдених гравців
    for row in rows:

        player = dict(row)  # Перетворюємо запис на словник

        # Виконуємо пошук за іменем або прізвищем
        if search.casefold() not in player["full_name"].casefold():
            continue  # Пропускаємо гравця без збігу

        # Формуємо запит для отримання актуальних команд
        teams_query = """
            SELECT DISTINCT clubs.name, clubs.league
            FROM career
            JOIN clubs ON career.club_id = clubs.id
            WHERE career.player_id = ?
            AND career.season = ?
            AND clubs.league IN (?, ?, ?, ?)
        """

        # Створюємо параметри запиту
        teams_params = [
            player["id"],
            CURRENT_SEASON
        ] + MAIN_LEAGUES

        teams_query += filters  # Враховуємо вибрані фільтри
        teams_params += filter_params  # Додаємо параметри фільтрації

        teams_query += " ORDER BY clubs.name, clubs.league"  # Сортуємо команди

        # Отримуємо команди гравця поточного сезону
        teams = conn.execute(
            teams_query, teams_params
        ).fetchall()

        player["teams"] = teams  # Додаємо команди до гравця

        players_list.append(player)  # Додаємо гравця до результатів

    conn.close()  # Закриваємо підключення до бази даних

    # Передаємо інформацію на сторінку каталогу
    return render_template(
        "players.html",
        players=players_list,
        leagues=leagues,
        clubs=clubs,
        search=search,
        selected_league=league,
        selected_club=club
    )


# Індивідуальна сторінка баскетболіста
@app.route("/player/<int:player_id>")
def player_profile(player_id):

    conn = get_db_connection()  # Підключаємося до бази даних

    # Отримуємо персональну інформацію про гравця
    player = conn.execute("""
        SELECT *
        FROM players
        WHERE id = ?
    """, (player_id,)).fetchone()

    # Перевіряємо наявність гравця
    if player is None:

        conn.close()  # Закриваємо підключення

        return "Гравця не знайдено", 404  # Повертаємо помилку

    # Отримуємо повну історію кар'єри гравця
    career = conn.execute("""
        SELECT career.*, clubs.name, clubs.league
        FROM career
        JOIN clubs ON career.club_id = clubs.id
        WHERE career.player_id = ?
        ORDER BY career.season DESC
    """, (player_id,)).fetchall()

    # Отримуємо статистику за всі сезони
    statistics = conn.execute("""
        SELECT statistics.*, clubs.name,
               clubs.league, career.season
        FROM statistics
        JOIN career ON statistics.career_id = career.id
        JOIN clubs ON career.club_id = clubs.id
        WHERE career.player_id = ?
        ORDER BY career.season DESC
    """, (player_id,)).fetchall()

    # Отримуємо досягнення баскетболіста
    achievements = conn.execute("""
        SELECT *
        FROM achievements
        WHERE player_id = ?
        ORDER BY year DESC
    """, (player_id,)).fetchall()

    conn.close()  # Закриваємо підключення

    # Передаємо інформацію на сторінку профілю
    return render_template(
        "player.html",
        player=player,
        career=career,
        statistics=statistics,
        achievements=achievements
    )


# Функція отримання статистики для порівняння
def get_comparison_stats(conn, player_id, season, league):

    # Отримуємо персональні характеристики гравця
    player = conn.execute("""
        SELECT full_name, height, weight
        FROM players
        WHERE id = ?
    """, (player_id,)).fetchone()

    # Отримуємо статистику за вибраний сезон і чемпіонат
    rows = conn.execute("""
        SELECT statistics.*
        FROM statistics
        JOIN career ON statistics.career_id = career.id
        JOIN clubs ON career.club_id = clubs.id
        WHERE career.player_id = ?
        AND career.season = ?
        AND clubs.league = ?
    """, (player_id, season, league)).fetchall()

    # Перевіряємо наявність інформації
    if not player or not rows:
        return None  # Повертаємо порожній результат

    # Створюємо список відомих значень кількості ігор
    game_values = [
        row["games"] for row in rows
        if row["games"] is not None
    ]

    # Створюємо словник результатів
    result = {
        "name": player["full_name"],  # Ім'я гравця
        "height": player["height"],  # Зріст
        "weight": player["weight"],  # Вага
        "league": league,  # Чемпіонат
        "games": sum(game_values) if game_values else None
    }

    # Визначаємо показники для порівняння
    fields = [
        "points",
        "rebounds",
        "assists",
        "minutes",
        "efficiency"
    ]

    # Перебираємо статистичні показники
    for field in fields:

        total = 0  # Загальна сума показника
        games = 0  # Кількість матчів

        # Перебираємо статистику за командами
        for row in rows:

            # Перевіряємо наявність даних
            if row[field] is not None and row["games"]:

                total += row[field] * row["games"]  # Накопичуємо суму
                games += row["games"]  # Накопичуємо кількість ігор

        # Розраховуємо середній показник за матч
        result[field] = round(total / games, 2) if games else None

    return result  # Повертаємо результати


# Сторінка порівняння баскетболістів
@app.route("/compare")
def compare():

    conn = get_db_connection()  # Підключаємося до бази даних

    player_a = request.args.get("player_a", type=int)  # Перший гравець
    player_b = request.args.get("player_b", type=int)  # Другий гравець

    season = request.args.get("season", "")  # Вибраний сезон

    league_a = request.args.get("league_a", "")  # Чемпіонат першого гравця
    league_b = request.args.get("league_b", "")  # Чемпіонат другого гравця

    # Отримуємо гравців, для яких доступна статистика
    players = conn.execute("""
        SELECT DISTINCT players.id, players.full_name
        FROM players
        JOIN career ON players.id = career.player_id
        JOIN statistics ON career.id = statistics.career_id
        ORDER BY players.full_name
    """).fetchall()

    # Отримуємо список доступних сезонів
    seasons = conn.execute("""
        SELECT DISTINCT career.season
        FROM career
        JOIN statistics ON career.id = statistics.career_id
        ORDER BY career.season DESC
    """).fetchall()

    leagues_a = []  # Чемпіонати першого гравця
    leagues_b = []  # Чемпіонати другого гравця

    message = ""  # Повідомлення для користувача
    warning = ""  # Попередження про різні чемпіонати

    result_a = None  # Статистика першого гравця
    result_b = None  # Статистика другого гравця

    # Перевіряємо, чи вибрано гравців та сезон
    if player_a and player_b and season:

        # Перевіряємо, чи вибрано різних гравців
        if player_a == player_b:

            message = "Оберіть двох різних баскетболістів."

        else:

            # Отримуємо чемпіонати першого гравця
            leagues_a = conn.execute("""
                SELECT DISTINCT clubs.league
                FROM career
                JOIN clubs ON career.club_id = clubs.id
                JOIN statistics ON career.id = statistics.career_id
                WHERE career.player_id = ?
                AND career.season = ?
                ORDER BY clubs.league
            """, (player_a, season)).fetchall()

            # Отримуємо чемпіонати другого гравця
            leagues_b = conn.execute("""
                SELECT DISTINCT clubs.league
                FROM career
                JOIN clubs ON career.club_id = clubs.id
                JOIN statistics ON career.id = statistics.career_id
                WHERE career.player_id = ?
                AND career.season = ?
                ORDER BY clubs.league
            """, (player_b, season)).fetchall()

            # Перевіряємо наявність статистики
            if not leagues_a or not leagues_b:

                message = "Один або обидва гравці не мають статистики за вибраний сезон."

            # Перевіряємо чемпіонат першого гравця
            if league_a not in [item["league"] for item in leagues_a]:
                league_a = ""  # Скидаємо недоступний чемпіонат

            # Перевіряємо чемпіонат другого гравця
            if league_b not in [item["league"] for item in leagues_b]:
                league_b = ""  # Скидаємо недоступний чемпіонат

            # Автоматично вибираємо єдиний доступний чемпіонат
            if len(leagues_a) == 1:
                league_a = leagues_a[0]["league"]

            # Автоматично вибираємо єдиний доступний чемпіонат
            if len(leagues_b) == 1:
                league_b = leagues_b[0]["league"]

    # Перевіряємо, чи натиснуто кнопку порівняння
    if request.args.get("league_a") and request.args.get("league_b"):

        # Перевіряємо правильність параметрів
        if player_a and player_b and season and league_a and league_b and not message:

            # Отримуємо статистику першого гравця
            result_a = get_comparison_stats(
                conn, player_a, season, league_a
            )

            # Отримуємо статистику другого гравця
            result_b = get_comparison_stats(
                conn, player_b, season, league_b
            )

            # Перевіряємо наявність результатів
            if not result_a or not result_b:

                message = "Недостатньо статистичних даних для порівняння."

            # Перевіряємо наявність назв чемпіонатів
            elif league_a == "Не вказано" or league_b == "Не вказано":

                warning = "Не вдалося визначити чемпіонат. Порівняння може бути неточним."

            # Перевіряємо відповідність чемпіонатів
            elif league_a != league_b:

                warning = "Гравці виступають у різних чемпіонатах. Порівняння може бути необ'єктивним через різний рівень конкуренції."

    conn.close()  # Закриваємо підключення

    # Передаємо інформацію на сторінку порівняння
    return render_template(
        "compare.html",
        players=players,
        seasons=seasons,
        player_a=player_a,
        player_b=player_b,
        season=season,
        leagues_a=leagues_a,
        leagues_b=leagues_b,
        league_a=league_a,
        league_b=league_b,
        message=message,
        warning=warning,
        result_a=result_a,
        result_b=result_b
    )

# Створюємо маршрут сторінки Залу слави
@app.route("/hall-of-fame")
def hall_of_fame():

    # Отримуємо вибрану користувачем категорію
    category = request.args.get("category", "")

    # Підключаємося до бази даних
    conn = get_db_connection()

    # Якщо користувач вибрав конкретну категорію
    if category:

        # Отримуємо записи вибраної категорії
        records = conn.execute("""
            SELECT *
            FROM hall_of_fame
            WHERE category = ?
            ORDER BY year DESC
        """, (category,)).fetchall()

    else:

        # Отримуємо всі записи Залу слави
        records = conn.execute("""
            SELECT *
            FROM hall_of_fame
            ORDER BY year DESC
        """).fetchall()

    # Отримуємо список усіх категорій
    categories = conn.execute("""
        SELECT DISTINCT category
        FROM hall_of_fame
        ORDER BY category
    """).fetchall()

    # Закриваємо підключення до бази
    conn.close()

    # Передаємо отримані дані до HTML-шаблону
    return render_template(
        "hall_of_fame.html",
        records=records,
        categories=categories,
        selected_category=category
    )

# Маршрут сторінки всіх новин
@app.route("/news")
def all_news():

    # Підключаємося до бази даних
    conn = get_db_connection()

    # Отримуємо всі новини з бази даних
    news = conn.execute("""
        SELECT *
        FROM news
        ORDER BY publication_date DESC, id DESC
    """).fetchall()

    # Закриваємо підключення до бази даних
    conn.close()

    # Передаємо новини до HTML-шаблону
    return render_template("news.html", news=news)
# Запуск вебзастосунку
if __name__ == "__main__":

    app.run(debug=True)  # Запускаємо локальний сервер