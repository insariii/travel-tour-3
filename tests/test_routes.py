from werkzeug.security import generate_password_hash
import app as app_module
import pytest


def create_user(username="testuser"):
    conn = app_module.get_db_connection()

    conn.execute(
        "INSERT INTO users (username, password) VALUES (?, ?)",
        (username, generate_password_hash("123456"))
    )

    conn.commit()

    user_id = conn.execute(
        "SELECT id FROM users WHERE username = ?",
        (username,)
    ).fetchone()["id"]

    conn.close()
    return user_id


def login_user(client, user_id, username="testuser"):
    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["username"] = username


# 1. Открытие страницы регистрации
def test_register_page(client):
    response = client.get("/register")

    assert response.status_code == 200
    assert "Регистрация" in response.get_data(as_text=True)


# 2. Открытие страницы входа
def test_login_page(client):
    response = client.get("/login")

    assert response.status_code == 200
    assert "Вход в аккаунт" in response.get_data(as_text=True)


# 3. Главная страница без авторизации
def test_home_without_login(client):
    response = client.get("/")

    assert response.status_code == 302
    assert "/login" in response.location


# 4. Успешная регистрация
def test_register_success(client):
    response = client.post("/register", data={
        "username": "newuser",
        "password": "123456"
    })

    assert response.status_code == 302

    conn = app_module.get_db_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE username = ?",
        ("newuser",)
    ).fetchone()
    conn.close()

    assert user is not None


# 5. Регистрация с неправильным паролем
@pytest.mark.parametrize("password", ["123", "12", ""])
def test_register_short_password(client, password):
    response = client.post("/register", data={
        "username": "newuser",
        "password": password
    })

    assert response.status_code == 200
    assert "минимум 6 символов" in response.get_data(as_text=True)


# 6. Успешный вход
def test_login_success(client):
    create_user()

    response = client.post("/login", data={
        "username": "testuser",
        "password": "123456"
    })

    assert response.status_code == 302

    with client.session_transaction() as session:
        assert session["username"] == "testuser"


# 7. Вход с неправильным паролем
@pytest.mark.parametrize("password", ["wrong", "123", ""])
def test_login_wrong_password(client, password):
    create_user()

    response = client.post("/login", data={
        "username": "testuser",
        "password": password
    })

    assert response.status_code == 200
    assert "Неправильное имя пользователя или пароль" in response.get_data(as_text=True)


# 8. Несуществующий тур
def test_tour_not_found(client):
    user_id = create_user()
    login_user(client, user_id)

    response = client.get("/tours/999")

    assert response.status_code == 404
    assert "Тур не найден" in response.get_data(as_text=True)


# 9. Добавление тура
def test_add_tour(client):
    user_id = create_user()
    login_user(client, user_id)

    response = client.post("/tours/add", data={
        "title": "Рим",
        "description": "Экскурсия по Риму",
        "country": "Италия",
        "duration": "5 дней",
        "price": "75000",
        "image": "",
        "category_id": "1"
    })

    assert response.status_code == 302

    conn = app_module.get_db_connection()
    tour = conn.execute(
        "SELECT * FROM tours WHERE title = ?",
        ("Рим",)
    ).fetchone()
    conn.close()

    assert tour is not None
    assert tour["user_id"] == user_id


# 10. Добавление тура с неправильными данными
def test_add_tour_without_title(client):
    user_id = create_user()
    login_user(client, user_id)

    response = client.post("/tours/add", data={
        "title": "",
        "description": "Описание",
        "country": "Италия",
        "duration": "5 дней",
        "price": "75000",
        "category_id": "1"
    })

    assert response.status_code == 200
    assert "Введите название тура" in response.get_data(as_text=True)


# 11. Проверка запрета доступа к чужому туру
def test_edit_chuzhogo_tour(client):
    owner_id = create_user("owner")
    other_id = create_user("other")

    conn = app_module.get_db_connection()
    conn.execute("""
        INSERT INTO tours
        (title, description, country, duration, price, category_id, user_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        "Париж", "Экскурсия", "Франция",
        "5 дней", 85000, 1, owner_id
    ))
    conn.commit()
    conn.close()

    login_user(client, other_id, "other")

    response = client.get("/tours/1/edit")

    assert response.status_code == 404


# 12. Удаление тура
def test_delete_tour(client):
    user_id = create_user()
    login_user(client, user_id)

    conn = app_module.get_db_connection()
    conn.execute("""
        INSERT INTO tours
        (title, description, country, duration, price, category_id, user_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        "Рим", "Экскурсия", "Италия",
        "5 дней", 75000, 1, user_id
    ))
    conn.commit()
    conn.close()

    response = client.post("/tours/1/delete")

    assert response.status_code == 302

    conn = app_module.get_db_connection()
    tour = conn.execute(
        "SELECT * FROM tours WHERE id = 1"
    ).fetchone()
    conn.close()

    assert tour is None
