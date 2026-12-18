import pytest
import sqlite3
import app as app_module
from flask.sessions import SecureCookieSessionInterface


@pytest.fixture
def app(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"

    def get_test_db():
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    monkeypatch.setattr(app_module, "get_db_connection", get_test_db)

    app_module.app.config.update({
        "TESTING": True,
        "SECRET_KEY": "test-key"
    })

    # В тестах используем сессии без файлового хранилища
    app_module.app.session_interface = SecureCookieSessionInterface()

    conn = get_test_db()

    conn.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        );

        CREATE TABLE categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE tours (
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
        );
    """)

    conn.execute(
        "INSERT INTO categories (name) VALUES (?)",
        ("Экскурсии",)
    )

    conn.commit()
    conn.close()

    yield app_module.app


@pytest.fixture
def client(app):
    return app.test_client()
