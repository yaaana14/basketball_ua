import sqlite3
from collections import defaultdict
from datetime import datetime
from database import get_db_connection, DB_PATH


# Функція очищення назви команди
def clean_name(name):

    name = name.replace("\\'", "'")
    name = name.replace("’", "'")
    name = name.replace("ʼ", "'")

    return " ".join(name.split())


# Функція порівняння назв команд
def key(name):

    return clean_name(name).casefold()


# Функція оцінювання повноти статистики
def rank(row):

    if row is None:
        return (-1, -1)

    games = (
        row["games"]
        if row["games"] is not None
        else -1
    )

    completeness = sum(
        value is not None for value in row
    )

    return games, completeness


# Функція усунення дублікатів команд
def fix_teams():

    conn = get_db_connection()

    # Формуємо назву резервної копії
    backup = DB_PATH.with_name(
        "basketball_before_teams_"
        + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        + ".db"
    )

    try:

        # Створюємо резервну копію бази
        with sqlite3.connect(backup) as dest:
            conn.backup(dest)

        # Виконуємо зміни в межах транзакції
        with conn:

            groups = defaultdict(list)

            # Отримуємо всі команди
            clubs = conn.execute("""
                SELECT *
                FROM clubs
                ORDER BY id
            """).fetchall()

            # Групуємо команди за назвою та лігою
            for club in clubs:

                group_key = (
                    key(club["name"]),
                    club["league"]
                )

                groups[group_key].append(club)

            merged = 0

            # Перебираємо групи команд
            for clubs in groups.values():

                # Вибираємо основний запис команди
                target = min(
                    clubs,
                    key=lambda c: (
                        c["name"] != clean_name(c["name"]),
                        c["id"]
                    )
                )

                for club in clubs:

                    if club["id"] == target["id"]:
                        continue

                    # Отримуємо записи кар'єри
                    careers = conn.execute("""
                        SELECT *
                        FROM career
                        WHERE club_id = ?
                    """, (club["id"],)).fetchall()

                    for career in careers:

                        # Шукаємо дубльований запис
                        duplicate = conn.execute("""
                            SELECT *
                            FROM career
                            WHERE club_id = ?
                            AND player_id = ?
                            AND season = ?
                        """, (
                            target["id"],
                            career["player_id"],
                            career["season"]
                        )).fetchone()

                        # Якщо дубліката немає,
                        # переносимо запис до основної команди
                        if duplicate is None:

                            conn.execute("""
                                UPDATE career
                                SET club_id = ?
                                WHERE id = ?
                            """, (
                                target["id"],
                                career["id"]
                            ))

                            continue

                        # Отримуємо статистику обох записів
                        a = conn.execute("""
                            SELECT *
                            FROM statistics
                            WHERE career_id = ?
                        """, (career["id"],)).fetchone()

                        b = conn.execute("""
                            SELECT *
                            FROM statistics
                            WHERE career_id = ?
                        """, (duplicate["id"],)).fetchone()

                        # Зберігаємо повнішу статистику
                        if rank(a) > rank(b):

                            conn.execute("""
                                DELETE FROM statistics
                                WHERE career_id = ?
                            """, (duplicate["id"],))

                            conn.execute("""
                                UPDATE statistics
                                SET career_id = ?
                                WHERE career_id = ?
                            """, (
                                duplicate["id"],
                                career["id"]
                            ))

                        # Зберігаємо додаткові відомості
                        conn.execute("""
                            UPDATE career
                            SET start_date = COALESCE(start_date, ?),
                                end_date = COALESCE(end_date, ?),
                                jersey_number = COALESCE(jersey_number, ?)
                            WHERE id = ?
                        """, (
                            career["start_date"],
                            career["end_date"],
                            career["jersey_number"],
                            duplicate["id"]
                        ))

                        # Видаляємо дубльований запис
                        conn.execute("""
                            DELETE FROM career
                            WHERE id = ?
                        """, (career["id"],))

                        merged += 1

                    # Зберігаємо інформацію про команду
                    conn.execute("""
                        UPDATE clubs
                        SET city = COALESCE(city, ?),
                            country = COALESCE(country, ?),
                            logo_url = COALESCE(logo_url, ?)
                        WHERE id = ?
                    """, (
                        club["city"],
                        club["country"],
                        club["logo_url"],
                        target["id"]
                    ))

                    # Видаляємо дубльовану команду
                    conn.execute("""
                        DELETE FROM clubs
                        WHERE id = ?
                    """, (club["id"],))

                # Зберігаємо очищену назву команди
                conn.execute("""
                    UPDATE clubs
                    SET name = ?
                    WHERE id = ?
                """, (
                    clean_name(target["name"]),
                    target["id"]
                ))

            # Перевіряємо зовнішні ключі
            if conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall():

                raise RuntimeError(
                    "Помилка зовнішніх ключів"
                )

            # Перевіряємо цілісність бази
            if conn.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0] != "ok":

                raise RuntimeError(
                    "Помилка цілісності бази даних"
                )

        print("Виправлення завершено успішно!")
        print("Об'єднано записів кар'єри:", merged)
        print("Резервна копія:", backup)

    finally:

        conn.close()


# Запуск скрипту
if __name__ == "__main__":

    fix_teams()