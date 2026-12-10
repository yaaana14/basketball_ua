import sqlite3
from datetime import datetime
from database import get_db_connection, DB_PATH


# Словник альтернативних назв чемпіонатів
aliases = {
    "Суперліга жінки": "Жіноча Суперліга",
    "Суперліга (жінки)": "Жіноча Суперліга",
    "Суперліга чоловіки": "Чоловіча Суперліга",
    "Суперліга (чоловіки)": "Чоловіча Суперліга",
    "Вища ліга (чоловіки)": "Чоловіча Вища ліга",
    "Вища ліга чоловіки": "Чоловіча Вища ліга",
    "Вища ліга (жінки)": "Жіноча Вища ліга",
    "Вища ліга жінки": "Жіноча Вища ліга"
}


# Функція виправлення назв чемпіонатів
def fix_leagues():

    conn = get_db_connection()

    # Формуємо назву резервної копії
    backup = DB_PATH.with_name(
        "basketball_before_normalize_"
        + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        + ".db"
    )

    try:

        # Створюємо резервну копію бази даних
        with sqlite3.connect(backup) as dest:
            conn.backup(dest)

        # Виконуємо зміни в межах транзакції
        with conn:

            merged = 0

            # Перебираємо альтернативні назви
            for old, new in aliases.items():

                clubs = conn.execute("""
                    SELECT *
                    FROM clubs
                    WHERE league = ?
                """, (old,)).fetchall()

                for club in clubs:

                    # Шукаємо клуб із правильною назвою ліги
                    target = conn.execute("""
                        SELECT *
                        FROM clubs
                        WHERE name = ?
                        AND league = ?
                    """, (
                        club["name"], new
                    )).fetchone()

                    # Якщо дубліката немає, перейменовуємо лігу
                    if target is None:

                        conn.execute("""
                            UPDATE clubs
                            SET league = ?
                            WHERE id = ?
                        """, (new, club["id"]))

                        continue

                    # Отримуємо записи кар'єри
                    careers = conn.execute("""
                        SELECT *
                        FROM career
                        WHERE club_id = ?
                    """, (club["id"],)).fetchall()

                    for career in careers:

                        # Шукаємо дубльований запис кар'єри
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
                        # переносимо запис до правильного клубу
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

                        # Отримуємо статистику першого запису
                        a = conn.execute("""
                            SELECT *
                            FROM statistics
                            WHERE career_id = ?
                        """, (career["id"],)).fetchone()

                        # Отримуємо статистику другого запису
                        b = conn.execute("""
                            SELECT *
                            FROM statistics
                            WHERE career_id = ?
                        """, (duplicate["id"],)).fetchone()

                        # Визначаємо повноту статистики
                        def rank(row):

                            if row is None:
                                return (-1, -1)

                            games = (
                                row["games"]
                                if row["games"] is not None
                                else -1
                            )

                            completeness = sum(
                                value is not None
                                for value in row
                            )

                            return games, completeness

                        # Залишаємо статистику з більшою
                        # кількістю зіграних матчів
                        if a is not None and rank(a) > rank(b):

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
                        for field in (
                            "start_date",
                            "end_date",
                            "jersey_number"
                        ):

                            conn.execute(f"""
                                UPDATE career
                                SET {field} = COALESCE({field}, ?)
                                WHERE id = ?
                            """, (
                                career[field],
                                duplicate["id"]
                            ))

                        # Видаляємо дубльований запис кар'єри
                        conn.execute("""
                            DELETE FROM career
                            WHERE id = ?
                        """, (career["id"],))

                        merged += 1

                    # Зберігаємо додаткову інформацію про клуб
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

                    # Видаляємо дубльований клуб
                    conn.execute("""
                        DELETE FROM clubs
                        WHERE id = ?
                    """, (club["id"],))

            # Перевіряємо цілісність зв'язків
            if conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall():

                raise RuntimeError(
                    "Помилка зовнішніх ключів"
                )

        # Виводимо результати
        print("Виправлення завершено успішно!")
        print("Об'єднано дублікатів:", merged)
        print("Резервна копія:", backup)

    finally:

        conn.close()


# Запуск скрипту
if __name__ == "__main__":
    fix_leagues()