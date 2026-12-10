
import sqlite3  # Підключаємо бібліотеку для роботи з SQLite
from pathlib import Path  # Підключаємо інструмент для роботи зі шляхами

# Визначаємо шлях до файлу бази даних
DB_PATH = Path(__file__).resolve().parent / "basketball.db"


# Функція для підключення до бази даних
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)  # Відкриваємо базу даних
    conn.row_factory = sqlite3.Row  # Доступ до даних за назвами полів
    conn.execute("PRAGMA foreign_keys = ON")  # Вмикаємо зовнішні ключі
    return conn  # Повертаємо створене підключення


# Функція для створення таблиць
def init_db():
    conn = get_db_connection()  # Підключаємося до бази
    cursor = conn.cursor()  # Створюємо об'єкт для SQL-запитів

    # Створюємо таблицю баскетболістів
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS players (
            id INTEGER PRIMARY KEY AUTOINCREMENT, -- Унікальний ID
            full_name TEXT NOT NULL, -- Ім'я та прізвище
            gender TEXT NOT NULL, -- Чоловіча або жіноча категорія
            birth_date TEXT, -- Дата народження
            nationality TEXT, -- Громадянство
            height INTEGER, -- Зріст у сантиметрах
            weight REAL, -- Вага у кілограмах
            wingspan INTEGER, -- Розмах рук у сантиметрах
            position TEXT, -- Ігрова позиція
            photo_url TEXT, -- Посилання на фотографію
            biography TEXT, -- Біографія
            source_url TEXT UNIQUE -- Посилання на джерело даних
        )
    """)  # Завершуємо створення таблиці

    # Створюємо таблицю баскетбольних клубів
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clubs (
            id INTEGER PRIMARY KEY AUTOINCREMENT, -- ID клубу
            name TEXT NOT NULL, -- Назва клубу
            city TEXT, -- Місто
            country TEXT DEFAULT 'Україна', -- Країна
            league TEXT NOT NULL, -- Назва ліги
            logo_url TEXT, -- Посилання на логотип
            UNIQUE(name, league) -- Заборона повторних записів
        )
    """)  # Завершуємо створення таблиці

    # Створюємо таблицю кар'єри гравців
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS career (
            id INTEGER PRIMARY KEY AUTOINCREMENT, -- ID запису
            player_id INTEGER NOT NULL, -- ID гравця
            club_id INTEGER NOT NULL, -- ID клубу
            season TEXT NOT NULL, -- Ігровий сезон
            start_date TEXT, -- Початок виступів
            end_date TEXT, -- Завершення виступів
            jersey_number INTEGER, -- Ігровий номер

            -- Зв'язок із таблицею гравців
            FOREIGN KEY (player_id)
                REFERENCES players(id) ON DELETE CASCADE,

            -- Зв'язок із таблицею клубів
            FOREIGN KEY (club_id)
                REFERENCES clubs(id),

            -- Заборона дублювання записів кар'єри
            UNIQUE(player_id, club_id, season)
        )
    """)  # Завершуємо створення таблиці

    # Створюємо таблицю статистичних показників
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS statistics (
            id INTEGER PRIMARY KEY AUTOINCREMENT, -- ID статистики
            career_id INTEGER NOT NULL UNIQUE, -- ID запису кар'єри
            games INTEGER, -- Кількість зіграних матчів
            minutes REAL, -- Середня кількість хвилин
            points REAL, -- Середня кількість очок
            rebounds REAL, -- Середня кількість підбирань
            assists REAL, -- Середня кількість передач
            steals REAL, -- Середня кількість перехоплень
            blocks REAL, -- Середня кількість блок-шотів
            turnovers REAL, -- Середня кількість втрат
            fg_percent REAL, -- Відсоток реалізації кидків
            three_percent REAL, -- Відсоток триочкових
            ft_percent REAL, -- Відсоток штрафних
            efficiency REAL, -- Індекс ефективності

            -- Зв'язок статистики з кар'єрою
            FOREIGN KEY (career_id)
                REFERENCES career(id) ON DELETE CASCADE
        )
    """)  # Завершуємо створення таблиці

    # Створюємо таблицю досягнень
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS achievements (
            id INTEGER PRIMARY KEY AUTOINCREMENT, -- ID досягнення
            player_id INTEGER NOT NULL, -- ID гравця
            title TEXT NOT NULL, -- Назва досягнення
            year INTEGER, -- Рік отримання
            description TEXT, -- Детальний опис

            -- Зв'язок із таблицею гравців
            FOREIGN KEY (player_id)
                REFERENCES players(id) ON DELETE CASCADE
        )
    """)  # Завершуємо створення таблиці

    # Створюємо таблицю новин
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS news (
            id INTEGER PRIMARY KEY AUTOINCREMENT, -- ID новини
            title TEXT NOT NULL, -- Заголовок
            summary TEXT, -- Короткий опис
            content TEXT, -- Повний текст
            publication_date TEXT NOT NULL, -- Дата публікації
            image_url TEXT, -- Посилання на зображення
            source_url TEXT UNIQUE, -- Джерело новини
            player_id INTEGER, -- Пов'язаний гравець

            -- Зв'язок новини з гравцем
            FOREIGN KEY (player_id)
                REFERENCES players(id) ON DELETE SET NULL
        )
    """)  # Завершуємо створення таблиці

    # Створюємо таблицю Залу слави
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS hall_of_fame (
            id INTEGER PRIMARY KEY AUTOINCREMENT, -- ID запису
            player_id INTEGER, -- ID гравця, якщо він відомий
            category TEXT NOT NULL, -- Категорія запису
            title TEXT NOT NULL, -- Назва або ім'я
            description TEXT, -- Детальний опис
            year INTEGER, -- Рік події
            photo_url TEXT, -- Посилання на фотографію
            source_url TEXT, -- Джерело інформації

            -- Зв'язок із таблицею гравців
            FOREIGN KEY (player_id)
                REFERENCES players(id) ON DELETE SET NULL
        )
    """)  # Завершуємо створення таблиці

    conn.commit()  # Зберігаємо зміни в базі даних
    conn.close()  # Закриваємо підключення

    print("Базу даних успішно створено!")  # Повідомлення про результат


# Перевіряємо, чи файл запущено безпосередньо
if __name__ == "__main__":
    init_db()  # Викликаємо функцію створення бази даних
