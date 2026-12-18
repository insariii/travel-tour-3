from flask import Flask, render_template, request, redirect, url_for, session
from flask_session import Session
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3
import os
import uuid


app = Flask(__name__)

app.config["SECRET_KEY"] = "travel-tour-secret-key"
app.config["SESSION_TYPE"] = "filesystem"

# Настройки загрузки фотографий
UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

Session(app)


# Проверка формата фотографии
def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# Сохранение фотографии
def save_image(file):
    if not file or file.filename == "":
        return None, None

    if not allowed_file(file.filename):
        return None, "Разрешены только изображения PNG, JPG, JPEG, GIF и WEBP"

    extension = secure_filename(file.filename).rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{extension}"

    file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

    return f"/static/uploads/{filename}", None


# Подключение к базе данных
def get_db_connection():
    conn = sqlite3.connect("travel.db")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# Создание таблиц
def init_db():
    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS tours (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            country TEXT NOT NULL,
            duration TEXT NOT NULL,
            price INTEGER NOT NULL,
            image TEXT,
            category_id INTEGER,
            user_id INTEGER,
            FOREIGN KEY (category_id) REFERENCES categories(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    categories = [
        "Пляжный отдых",
        "Экскурсии",
        "Городской отдых"
    ]

    for category in categories:
        conn.execute(
            "INSERT OR IGNORE INTO categories (name) VALUES (?)",
            (category,)
        )

    # Добавляем старые туры при первом создании базы
    count = conn.execute("SELECT COUNT(*) FROM tours").fetchone()[0]

    if count == 0:
        tours = [
            (
                "Мальдивы",
                "Отдых на красивых пляжах с чистой водой и белым песком.",
                "Мальдивы",
                "7 дней",
                120000,
                "https://images.unsplash.com/photo-1514282401047-d79a71a590e8?w=600",
                "Пляжный отдых"
            ),
            (
                "Париж",
                "Экскурсионный тур по красивому городу Парижу.",
                "Франция",
                "5 дней",
                85000,
                "https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=600",
                "Экскурсии"
            ),
            (
                "Анталия",
                "Отдых в комфортабельном отеле на берегу моря.",
                "Турция",
                "10 дней",
                95000,
                "https://images.unsplash.com/photo-1516483638261-f4dbaf036963?w=600",
                "Пляжный отдых"
            )
        ]

        for tour in tours:
            category = conn.execute(
                "SELECT id FROM categories WHERE name = ?",
                (tour[6],)
            ).fetchone()

            conn.execute("""
                INSERT INTO tours
                (title, description, country, duration, price, image, category_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                tour[0], tour[1], tour[2], tour[3],
                tour[4], tour[5], category["id"]
            ))

    conn.commit()
    conn.close()


# Проверка входа пользователя
def login_required():
    return "user_id" in session


# Главная страница и поиск
@app.route("/")
def index():
    if not login_required():
        return redirect(url_for("login"))

    search_query = request.args.get("q", "").strip()

    conn = get_db_connection()

    tours = conn.execute("""
        SELECT tours.*, categories.name AS category_name
        FROM tours
        LEFT JOIN categories ON tours.category_id = categories.id
        WHERE tours.user_id = ?
        AND (tours.title LIKE ? OR tours.country LIKE ?)
        ORDER BY tours.id DESC
    """, (
        session["user_id"],
        "%" + search_query + "%",
        "%" + search_query + "%"
    )).fetchall()

    conn.close()

    return render_template(
        "index.html",
        tours=tours,
        search_query=search_query
    )


# Подробная информация о туре
@app.route("/tours/<int:tour_id>")
def detail(tour_id):
    if not login_required():
        return redirect(url_for("login"))

    conn = get_db_connection()

    tour = conn.execute("""
        SELECT tours.*, categories.name AS category_name
        FROM tours
        LEFT JOIN categories ON tours.category_id = categories.id
        WHERE tours.id = ? AND tours.user_id = ?
    """, (tour_id, session["user_id"])).fetchone()

    conn.close()

    if tour is None:
        return "Тур не найден", 404

    return render_template("detail.html", tour=tour)


# Форма добавления тура
@app.route("/tours/add", methods=["GET", "POST"])
def add_tour():
    if not login_required():
        return redirect(url_for("login"))

    conn = get_db_connection()
    categories = conn.execute("SELECT * FROM categories").fetchall()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        country = request.form.get("country", "").strip()
        duration = request.form.get("duration", "").strip()
        price = request.form.get("price", "").strip()
        category_id = request.form.get("category_id", "")

        errors = []

        if not title:
            errors.append("Введите название тура")
        if not description:
            errors.append("Введите описание тура")
        if not country:
            errors.append("Введите страну")
        if not duration:
            errors.append("Введите продолжительность тура")
        if not price or not price.isdigit():
            errors.append("Введите правильную цену")
        if not category_id or not category_id.isdigit():
            errors.append("Выберите категорию")

        image = None

        if not errors:
            image, image_error = save_image(request.files.get("image"))

            if image_error:
                errors.append(image_error)

        if errors:
            conn.close()
            return render_template(
                "add.html",
                errors=errors,
                categories=categories,
                title=title,
                description=description,
                country=country,
                duration=duration,
                price=price
            )

        conn.execute("""
            INSERT INTO tours
            (title, description, country, duration, price, image, category_id, user_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            title, description, country, duration,
            int(price), image, int(category_id), session["user_id"]
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("index"))

    conn.close()
    return render_template("add.html", categories=categories)


# Редактирование тура
@app.route("/tours/<int:tour_id>/edit", methods=["GET", "POST"])
def edit_tour(tour_id):
    if not login_required():
        return redirect(url_for("login"))

    conn = get_db_connection()

    tour = conn.execute("""
        SELECT * FROM tours
        WHERE id = ? AND user_id = ?
    """, (tour_id, session["user_id"])).fetchone()

    categories = conn.execute("SELECT * FROM categories").fetchall()

    if tour is None:
        conn.close()
        return "Тур не найден", 404

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        country = request.form.get("country", "").strip()
        duration = request.form.get("duration", "").strip()
        price = request.form.get("price", "").strip()
        category_id = request.form.get("category_id", "")

        errors = []

        if not title:
            errors.append("Введите название тура")
        if not description:
            errors.append("Введите описание тура")
        if not country:
            errors.append("Введите страну")
        if not duration:
            errors.append("Введите продолжительность тура")
        if not price or not price.isdigit():
            errors.append("Введите правильную цену")
        if not category_id or not category_id.isdigit():
            errors.append("Выберите категорию")

        image = tour["image"]

        if not errors:
            new_image, image_error = save_image(request.files.get("image"))

            if image_error:
                errors.append(image_error)
            elif new_image:
                image = new_image

        if errors:
            conn.close()
            return render_template(
                "edit.html",
                tour=tour,
                categories=categories,
                errors=errors,
                title=title,
                description=description,
                country=country,
                duration=duration,
                price=price,
                image=image
            )

        conn.execute("""
            UPDATE tours
            SET title = ?, description = ?, country = ?,
                duration = ?, price = ?, image = ?, category_id = ?
            WHERE id = ? AND user_id = ?
        """, (
            title, description, country, duration,
            int(price), image, int(category_id),
            tour_id, session["user_id"]
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("detail", tour_id=tour_id))

    conn.close()
    return render_template(
        "edit.html",
        tour=tour,
        categories=categories
    )


# Удаление тура
@app.route("/tours/<int:tour_id>/delete", methods=["POST"])
def delete_tour(tour_id):
    if not login_required():
        return redirect(url_for("login"))

    conn = get_db_connection()

    conn.execute("""
        DELETE FROM tours
        WHERE id = ? AND user_id = ?
    """, (tour_id, session["user_id"]))

    conn.commit()
    conn.close()

    return redirect(url_for("index"))


# Регистрация
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        errors = []

        if not username:
            errors.append("Введите имя пользователя")
        if len(password) < 6:
            errors.append("Пароль должен содержать минимум 6 символов")

        if errors:
            return render_template("register.html", errors=errors)

        password_hash = generate_password_hash(password)

        conn = get_db_connection()

        try:
            conn.execute("""
                INSERT INTO users (username, password)
                VALUES (?, ?)
            """, (username, password_hash))

            user_id = conn.execute(
                "SELECT id FROM users WHERE username = ?",
                (username,)
            ).fetchone()["id"]

            # Первые три тура передаются первому зарегистрированному пользователю
            conn.execute("""
                UPDATE tours SET user_id = ?
                WHERE user_id IS NULL
            """, (user_id,))

            conn.commit()
            session["user_id"] = user_id
            session["username"] = username

            conn.close()
            return redirect(url_for("index"))

        except sqlite3.IntegrityError:
            conn.close()
            return render_template(
                "register.html",
                errors=["Такое имя пользователя уже занято"]
            )

    return render_template("register.html")


# Вход
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = get_db_connection()

        user = conn.execute("""
            SELECT * FROM users WHERE username = ?
        """, (username,)).fetchone()

        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("index"))

        return render_template(
            "login.html",
            errors=["Неправильное имя пользователя или пароль"]
        )

    return render_template("login.html")


# Выход
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)