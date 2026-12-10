from database import get_db_connection  # Підключаємо базу даних


# Створюємо список видатних спортсменів та історичних досягнень
records = [

    {
        "category": "Видатні гравці",
        "title": "Олександр Волков",
        "description": (
            "Олімпійський чемпіон 1988 року у складі збірної СРСР. "
            "Виступав у НБА за Атланта Гокс. "
            "Увійшов до Залу слави ФІБА класу 2020 року."
        ),
        "year": 2020,
        "photo_url": None,
        "source_url": "https://about.fiba.basketball/en/fiba-hall-of-fame/hall-of-famers/alexander-volkov"
    },

    {
        "category": "Видатні гравці",
        "title": "Станіслав Медведенко",
        "description": (
            "Український баскетболіст, який виступав у НБА. "
            "Дворазовий чемпіон НБА у складі Лос-Анджелес Лейкерс "
            "у 2001 та 2002 роках."
        ),
        "year": 2002,
        "photo_url": None,
        "source_url": "https://www.ultimatenba.com/en/players/country/ukraine/"
    },

    {
        "category": "Видатні гравці",
        "title": "Святослав Михайлюк",
        "description": (
            "Український баскетболіст, вихованець Черкаських Мавп. "
            "У 2024 році став чемпіоном НБА "
            "у складі Бостон Селтікс."
        ),
        "year": 2024,
        "photo_url": None,
        "source_url": "https://www.ultimatenba.com/en/players/country/ukraine/"
    },

    {
        "category": "Видатні гравці",
        "title": "Віталій Потапенко",
        "description": (
            "Український центровий, який провів одинадцять сезонів у НБА. "
            "Після завершення ігрової кар'єри працював тренером."
        ),
        "year": 1996,
        "photo_url": None,
        "source_url": "https://www.ultimatenba.com/en/players/country/ukraine/"
    },

    {
        "category": "Видатні гравці",
        "title": "Олексій Лень",
        "description": (
            "Український центровий, обраний під п'ятим номером "
            "драфту НБА 2013 року. "
            "Виступав за низку клубів Національної баскетбольної асоціації."
        ),
        "year": 2013,
        "photo_url": None,
        "source_url": "https://www.ultimatenba.com/en/players/country/ukraine/"
    },

    {
        "category": "Видатні гравці",
        "title": "Сергій Гладир",
        "description": (
            "Український баскетболіст, який виступав у чемпіонатах "
            "Іспанії та Франції. "
            "Один із ключових гравців збірної України на Євробаскеті 2013 року."
        ),
        "year": 2013,
        "photo_url": None,
        "source_url": "https://fbu.ua/news/sergiy-gladir--rekordniy-uspih-na-vrobasketi-ta-nedosyazhna-mriya-pro-nba"
    },

    {
        "category": "Видатні гравці",
        "title": "Андрій Агафонов",
        "description": (
            "Український центровий, чемпіон Суперліги 2011 року "
            "у складі Будівельника. "
            "Виступав за національну збірну України."
        ),
        "year": 2011,
        "photo_url": None,
        "source_url": "https://fbu.ua/news/pdsumki-2025-roku-v-ukranskomu-basketbol-klyuchov-pod-ta-dosyagnennya"
    },

    {
        "category": "Видатні гравці",
        "title": "Олена Жирко",
        "description": (
            "Українська баскетболістка, олімпійська чемпіонка "
            "1992 року у складі Об'єднаної команди."
        ),
        "year": 1992,
        "photo_url": None,
        "source_url": "https://vue.gov.ua/Баскетбол"
    },

    {
        "category": "Видатні гравці",
        "title": "Марина Ткаченко",
        "description": (
            "Українська баскетболістка, яка здобула золоту медаль "
            "Олімпійських ігор 1992 року в Барселоні "
            "у складі Об'єднаної команди."
        ),
        "year": 1992,
        "photo_url": None,
        "source_url": "https://vue.gov.ua/Баскетбол"
    },

    {
        "category": "Видатні гравці",
        "title": "Ніна Климова",
        "description": (
            "Видатна баскетболістка, дворазова чемпіонка світу "
            "1971 та 1975 років у складі збірної СРСР."
        ),
        "year": 1975,
        "photo_url": None,
        "source_url": "https://vue.gov.ua/Баскетбол"
    },

    {
        "category": "Видатні гравці",
        "title": "Олександр Сальников",
        "description": (
            "Видатний баскетболіст, чемпіон світу 1974 року "
            "у складі збірної СРСР."
        ),
        "year": 1974,
        "photo_url": None,
        "source_url": "https://vue.gov.ua/Баскетбол"
    },

    {
        "category": "Видатні гравці",
        "title": "Анатолій Поливода",
        "description": (
            "Видатний український баскетболіст, "
            "чемпіон світу 1967 року у складі збірної СРСР."
        ),
        "year": 1967,
        "photo_url": None,
        "source_url": "https://vue.gov.ua/Баскетбол"
    },

    {
        "category": "Історичні досягнення",
        "title": "Золото Олімпійських ігор у Сеулі",
        "description": (
            "Олександр Волков здобув золоту медаль "
            "Олімпійських ігор 1988 року у складі збірної СРСР."
        ),
        "year": 1988,
        "photo_url": None,
        "source_url": "https://about.fiba.basketball/en/fiba-hall-of-fame/hall-of-famers/alexander-volkov"
    },

    {
        "category": "Історичні досягнення",
        "title": "Дебют України на чоловічому Євробаскеті",
        "description": (
            "У 1997 році чоловіча збірна незалежної України "
            "вперше взяла участь у фінальному турнірі чемпіонату Європи."
        ),
        "year": 1997,
        "photo_url": None,
        "source_url": "https://fbu.ua/news/ievrobasket-2015-istoriya-vistupiv-ukrayini-na-chempionatah-ievropi"
    },

    {
        "category": "Історичні досягнення",
        "title": "Шосте місце на Євробаскеті",
        "description": (
            "Чоловіча збірна України посіла шосте місце "
            "на чемпіонаті Європи 2013 року у Словенії."
        ),
        "year": 2013,
        "photo_url": None,
        "source_url": "https://vue.gov.ua/Спорт_в_Україні"
    },

    {
        "category": "Історичні досягнення",
        "title": "Олімпійське золото українських баскетболісток",
        "description": (
            "Олена Жирко та Марина Ткаченко здобули золоті медалі "
            "Олімпійських ігор 1992 року у складі Об'єднаної команди."
        ),
        "year": 1992,
        "photo_url": None,
        "source_url": "https://vue.gov.ua/Баскетбол"
    },

    {
        "category": "Історичні досягнення",
        "title": "Українець у Залі слави ФІБА",
        "description": (
            "Олександра Волкова включили до Залу слави ФІБА "
            "класу 2020 року. "
            "Офіційна церемонія відбулася у червні 2021 року."
        ),
        "year": 2021,
        "photo_url": None,
        "source_url": "https://fbu.ua/news/oleksandr-volkov-oficiyno-vvedeniy-do-zali-slavi-fba"
    },

    {
        "category": "Рекорди та титули",
        "title": "34 очки Олександра Лохманчука",
        "description": (
            "12 листопада 1995 року Олександр Лохманчук набрав "
            "34 очки у матчі збірної України проти Нідерландів."
        ),
        "year": 1995,
        "photo_url": None,
        "source_url": "https://www.fbu.ua/news/golovn-ndivdualn-perfomansi-roku-v-ukranskomu-basketbol"
    },

    {
        "category": "Рекорди та титули",
        "title": "33 очки Олександра Ковляра",
        "description": (
            "У 2025 році Олександр Ковляр набрав 33 очки "
            "у матчі проти Словаччини, встановивши на той момент "
            "рекорд збірної України у кваліфікаціях чемпіонату світу."
        ),
        "year": 2025,
        "photo_url": None,
        "source_url": "https://www.fbu.ua/news/golovn-ndivdualn-perfomansi-roku-v-ukranskomu-basketbol"
    },

    {
        "category": "Рекорди та титули",
        "title": "Кубок Ліліан Ронкетті",
        "description": (
            "У 1988 році жіноча команда Динамо Київ "
            "здобула європейський клубний трофей — Кубок Ліліан Ронкетті."
        ),
        "year": 1988,
        "photo_url": None,
        "source_url": "https://vue.gov.ua/Баскетбол"
    }

]


# Відкриваємо підключення до бази даних
conn = get_db_connection()

# Створюємо лічильник доданих записів
added = 0

# Створюємо лічильник наявних записів
skipped = 0


# Перебираємо всі записи зі списку
for record in records:

    # Перевіряємо, чи такий запис уже існує
    existing = conn.execute("""
        SELECT id
        FROM hall_of_fame
        WHERE title = ?
        AND category = ?
        AND year = ?
    """, (
        record["title"],
        record["category"],
        record["year"]
    )).fetchone()

    # Якщо запис уже існує
    if existing:

        skipped += 1  # Збільшуємо лічильник пропущених записів

        print("Вже існує:", record["title"])

        continue  # Переходимо до наступного запису

    # Початково зв'язок із гравцем відсутній
    player_id = None

    # Перевіряємо, чи запис належить до категорії гравців
    if record["category"] == "Видатні гравці":

        # Шукаємо спортсмена в таблиці players
        player = conn.execute("""
            SELECT id
            FROM players
            WHERE full_name = ?
        """, (record["title"],)).fetchone()

        # Якщо спортсмен є в каталозі
        if player:

            player_id = player["id"]  # Зберігаємо його ID

    # Додаємо інформацію до таблиці Залу слави
    conn.execute("""
        INSERT INTO hall_of_fame (
            player_id,
            category,
            title,
            description,
            year,
            photo_url,
            source_url
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        player_id,
        record["category"],
        record["title"],
        record["description"],
        record["year"],
        record["photo_url"],
        record["source_url"]
    ))

    added += 1  # Збільшуємо кількість доданих записів

    print("Додано:", record["title"])


# Зберігаємо зміни в базі даних
conn.commit()

# Закриваємо підключення до бази
conn.close()


# Виводимо підсумки роботи програми
print("-----------------------------------")
print("Наповнення Залу слави завершено!")
print("Додано записів:", added)
print("Вже існувало записів:", skipped)
print("-----------------------------------")