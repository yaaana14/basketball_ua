import subprocess  # Підключаємо запуск інших Python-файлів
import sys  # Отримуємо шлях до поточного Python
from pathlib import Path  # Працюємо зі шляхами до файлів
from datetime import datetime  # Отримуємо поточну дату і час
from threading import Lock  # Запобігаємо одночасному запуску парсерів

# Підключаємо планувальник завдань
from apscheduler.schedulers.blocking import BlockingScheduler


# Визначаємо головну папку проєкту
BASE_DIR = Path(__file__).resolve().parent

# Створюємо планувальник
scheduler = BlockingScheduler(timezone="Europe/Kyiv")

# Створюємо блокування для парсерів
update_lock = Lock()


# Функція виведення поточного часу
def print_time():

    # Виводимо дату та час
    print(datetime.now().strftime("%d.%m.%Y %H:%M:%S"))


# Функція запуску Python-файлу
def run_script(filename):

    # Формуємо шлях до файлу
    file_path = BASE_DIR / filename

    # Виводимо назву парсера
    print("\nЗапуск:", filename)

    # Запускаємо Python-файл
    subprocess.run(
        [sys.executable, str(file_path)],
        cwd=str(BASE_DIR),
        check=True
    )

    # Повідомляємо про завершення
    print("Завершено:", filename)


# Функція оновлення новин
def update_news():

    # Очікуємо завершення інших парсерів
    with update_lock:

        # Виводимо повідомлення
        print("\nПочаток оновлення новин")

        # Виводимо поточний час
        print_time()

        try:

            # Запускаємо парсер новин
            run_script("scraper_news.py")

            # Повідомляємо про успішне завершення
            print("Новини успішно оновлено!")

        except Exception as error:

            # Виводимо повідомлення про помилку
            print("Помилка оновлення новин:", error)


# Функція оновлення статистики
def update_statistics():

    # Запобігаємо одночасній роботі парсерів
    with update_lock:

        # Виводимо повідомлення
        print("\nПочаток оновлення статистики")

        # Виводимо поточний час
        print_time()

        try:

            # Оновлюємо історію кар'єри
            run_script("scraper_career.py")

            # Оновлюємо статистику поточного сезону
            run_script("scraper_stats.py")

            # Повідомляємо про завершення
            print("Статистику успішно оновлено!")

        except Exception as error:

            # Виводимо повідомлення про помилку
            print("Помилка оновлення статистики:", error)


# Функція повного оновлення каталогу
def update_catalog():

    # Запобігаємо одночасній роботі парсерів
    with update_lock:

        # Виводимо повідомлення
        print("\nПочаток повного оновлення каталогу")

        # Виводимо поточний час
        print_time()

        try:

            # Отримуємо актуальний список гравців
            run_script("parse_players.py")

            # Додаємо нових гравців та оновлюємо профілі
            run_script("scraper.py")

            # Завантажуємо історію кар'єри
            run_script("scraper_career.py")

            # Завантажуємо актуальну статистику
            run_script("scraper_stats.py")

            # Повідомляємо про завершення
            print("Каталог успішно оновлено!")

        except Exception as error:

            # Виводимо повідомлення про помилку
            print("Помилка оновлення каталогу:", error)


# Перевіряємо, чи запущено файл напряму
if __name__ == "__main__":

    # Налаштовуємо оновлення новин щогодини
    scheduler.add_job(
        update_news,
        "interval",
        hours=1,
        id="news",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=3600
    )

    # Налаштовуємо оновлення статистики кожні 3 години
    scheduler.add_job(
        update_statistics,
        "interval",
        hours=3,
        id="statistics",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=10800
    )

    # Налаштовуємо оновлення каталогу кожні 24 години
    scheduler.add_job(
        update_catalog,
        "interval",
        hours=24,
        id="catalog",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=86400
    )

    # Повідомляємо про запуск програми
    print("Автоматичне оновлення UA Hoops запущено!")

    # Виводимо розклад оновлень
    print("Новини: кожну годину")
    print("Статистика: кожні 3 години")
    print("Каталог: кожні 24 години")

    try:

        # Оновлюємо новини одразу після запуску
        update_news()

        # Запускаємо планувальник
        scheduler.start()

    except (KeyboardInterrupt, SystemExit):

        # Повідомляємо про зупинку програми
        print("Автоматичне оновлення зупинено.")