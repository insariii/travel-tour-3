import pytest
import io
import os

from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.datastructures import FileStorage
from app import allowed_file, save_image


# Проверка правильного пароля
def test_correct_password():
    password = "123456"
    password_hash = generate_password_hash(password)

    assert check_password_hash(password_hash, password)


# Проверка неправильного пароля
def test_wrong_password():
    password_hash = generate_password_hash("123456")

    assert not check_password_hash(password_hash, "654321")


# Проверка пароля разной длины
@pytest.mark.parametrize("password, result", [
    ("123456", True),
    ("12345", False),
    ("", False),
    ("abcdef", True)
])
def test_password_length(password, result):
    assert (len(password) >= 6) == result


# Проверка правильной цены тура
@pytest.mark.parametrize("price, result", [
    ("75000", True),
    ("1000", True),
    ("abc", False),
    ("", False),
    ("-500", False)
])
def test_tour_price(price, result):
    assert price.isdigit() == result


# Проверка названия тура
@pytest.mark.parametrize("title, result", [
    ("Рим", True),
    ("Париж", True),
    ("", False),
    ("   ", False)
])
def test_tour_title(title, result):
    assert bool(title.strip()) == result


# Проверка имени пользователя
def test_username():
    username = "testuser"

    assert username.strip() != ""


# Проверка разрешённых форматов файлов
@pytest.mark.parametrize("filename, result", [
    ("photo.jpg", True),
    ("photo.png", True),
    ("photo.webp", True),
    ("document.pdf", False),
    ("photo.txt", False),
    ("photo", False)
])
def test_allowed_file(filename, result):
    assert allowed_file(filename) == result


# Проверка сохранения фотографии
def test_save_image(app, tmp_path):
    upload_folder = tmp_path / "uploads"
    upload_folder.mkdir()

    app.config["UPLOAD_FOLDER"] = str(upload_folder)

    file = FileStorage(
        stream=io.BytesIO(b"test image"),
        filename="photo.jpg"
    )

    image_path, error = save_image(file)

    assert error is None
    assert image_path.startswith("/static/uploads/")

    filename = image_path.split("/")[-1]

    assert os.path.exists(upload_folder / filename)
