import requests  # Бібліотека для HTTP-запитів
from bs4 import BeautifulSoup  # Бібліотека для парсингу HTML
from urllib.parse import urljoin  # Формування повних посилань
from datetime import datetime  # Робота з датами
from database import get_db_connection  # Підключення до бази даних


# Функція для завантаження новин
def scrape_news():

    # Адреса сайту ФБУ
    base_url = "https://fbu.ua"

    # Адреса сторінки новин
    url = base_url + "/news"

    # Надсилаємо запит до сайту
    response = requests.get(url, timeout=30)

    # Перевіряємо успішність запиту
    response.raise_for_status()

    # Отримуємо HTML-код сторінки
    soup = BeautifulSoup(response.content, "html.parser")

    # Знаходимо всі блоки новин
    news_items = soup.select(".item_news_one")

    # Виводимо кількість знайдених новин
    print("Знайдено новин:", len(news_items))

    # Підключаємося до бази даних
    conn = get_db_connection()

    # Створюємо лічильник нових записів
    added = 0

    # Створюємо лічильник наявних записів
    skipped = 0

    # Перебираємо новини у зворотному порядку
    # Найновіші новини будуть мати більші ID
    for item in reversed(news_items):

        # Знаходимо заголовок новини
        title_element = item.select_one("a.title")

        # Знаходимо дату публікації
        date_element = item.select_one(".date")

        # Знаходимо короткий опис
        summary_element = item.select_one(".short_text")

        # Знаходимо фотографію
        image_element = item.select_one(".img_block img")

        # Пропускаємо новину без заголовка, дати або посилання
        if not title_element or not date_element:
            continue

        if not title_element.get("href"):
            continue

        # Отримуємо текст заголовка
        title = title_element.get_text(strip=True)

        # Формуємо повне посилання на новину
        source_url = urljoin(base_url, title_element["href"])

        # Отримуємо дату публікації
        date_text = date_element.get_text(strip=True)

        # Перетворюємо дату у формат YYYY-MM-DD
        try:
            publication_date = datetime.strptime(
                date_text, "%d.%m.%Y"
            ).strftime("%Y-%m-%d")

        # Пропускаємо новину з некоректною датою
        except ValueError:
            print("Некоректна дата:", date_text)
            continue

        # Отримуємо короткий опис новини
        summary = ""

        if summary_element:
            summary = summary_element.get_text(" ", strip=True)

        # Створюємо змінну для посилання на фото
        image_url = None

        # Формуємо повне посилання на фотографію
        if image_element and image_element.get("src"):
            image_url = urljoin(
                base_url, image_element["src"]
            )

        # Перевіряємо, чи є така новина в базі
        existing_news = conn.execute(
            "SELECT id FROM news WHERE source_url = ?",
            (source_url,)
        ).fetchone()

        # Якщо новина вже існує, пропускаємо її
        if existing_news:
            skipped += 1
            continue

        # Додаємо новину до бази даних
        conn.execute("""
            INSERT INTO news (
                title,
                summary,
                publication_date,
                image_url,
                source_url
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            title,
            summary,
            publication_date,
            image_url,
            source_url
        ))

        # Збільшуємо лічильник доданих новин
        added += 1

        # Виводимо заголовок доданої новини
        print("Додано:", title)

    # Зберігаємо зміни у базі даних
    conn.commit()

    # Закриваємо підключення до бази
    conn.close()

    # Виводимо результати роботи програми
    print("------------------------------")
    print("Завантаження завершено!")
    print("Додано новин:", added)
    print("Пропущено наявних новин:", skipped)


# Запускаємо функцію при запуску цього файлу
if __name__ == "__main__":
    scrape_news()