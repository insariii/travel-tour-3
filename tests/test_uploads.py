import io
import os
import app as app_module
from werkzeug.security import generate_password_hash


def create_user():
    conn = app_module.get_db_connection()

    conn.execute(
        "INSERT INTO users (username, password) VALUES (?, ?)",
        ("uploaduser", generate_password_hash("123456"))
    )

    user_id = conn.execute(
        "SELECT id FROM users WHERE username = ?",
        ("uploaduser",)
    ).fetchone()["id"]

    conn.commit()
    conn.close()

    return user_id


def login_user(client, user_id):
    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["username"] = "uploaduser"


def test_upload_image(client, app, tmp_path):
    upload_folder = tmp_path / "uploads"
    upload_folder.mkdir()

    app.config["UPLOAD_FOLDER"] = str(upload_folder)

    user_id = create_user()
    login_user(client, user_id)

    category_id = 1

    response = client.post(
        "/tours/add",
        data={
            "title": "Испания",
            "description": "Отдых у моря",
            "country": "Испания",
            "duration": "4 дня",
            "price": "50000",
            "category_id": str(category_id),
            "image": (
                io.BytesIO(b"test image"),
                "photo.jpg"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 302

    conn = app_module.get_db_connection()
    tour = conn.execute(
        "SELECT image FROM tours WHERE title = ?",
        ("Испания",)
    ).fetchone()
    conn.close()

    assert tour is not None
    assert tour["image"].startswith("/static/uploads/")

    filename = tour["image"].split("/")[-1]
    assert os.path.exists(upload_folder / filename)


def test_upload_invalid_file(client, app, tmp_path):
    upload_folder = tmp_path / "uploads"
    upload_folder.mkdir()

    app.config["UPLOAD_FOLDER"] = str(upload_folder)

    user_id = create_user()
    login_user(client, user_id)

    response = client.post(
        "/tours/add",
        data={
            "title": "Италия",
            "description": "Путешествие",
            "country": "Италия",
            "duration": "5 дней",
            "price": "60000",
            "category_id": "1",
            "image": (
                io.BytesIO(b"not an image"),
                "document.txt"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 200
    assert "Разрешены только изображения" in response.get_data(as_text=True)