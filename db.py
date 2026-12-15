"""Модуль подключения к базе данных SQLite."""
import sqlite3

from flask import current_app, g


def get_db():
    """Возвращает соединение с БД в контексте запроса."""
    if "db" not in g:
        database = current_app.config["DATABASE"]
        if database == ":memory:":
            if "db_shared" not in g:
                g.db_shared = sqlite3.connect(":memory:", timeout=10)
                g.db_shared.row_factory = sqlite3.Row
                g.db_shared.execute("PRAGMA foreign_keys = ON")
            g.db = g.db_shared
        else:
            g.db = sqlite3.connect(database, timeout=10)
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(exc=None):
    """Закрывает соединение при завершении запроса."""
    db = g.pop("db", None)
    shared = g.pop("db_shared", None)
    if db is not None and db is not shared:
        db.close()


def query(sql, params=(), one=False):
    """Выполняет SELECT и возвращает результат."""
    cur = get_db().execute(sql, params)
    rows = cur.fetchall()
    cur.close()
    if one:
        return rows[0] if rows else None
    return rows


def execute(sql, params=()):
    """Выполняет INSERT/UPDATE/DELETE с фиксацией транзакции."""
    db = get_db()
    cur = db.execute(sql, params)
    db.commit()
    last_id = cur.lastrowid
    cur.close()
    return last_id


SCHEMA = """
CREATE TABLE IF NOT EXISTS product (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    title         TEXT    NOT NULL,
    category      TEXT    NOT NULL,
    rate          REAL    NOT NULL,
    description   TEXT    NOT NULL,
    min_amount    INTEGER NOT NULL,
    terms         INTEGER NOT NULL,
    is_active     INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS manager (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    login         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    full_name     TEXT    NOT NULL,
    role          TEXT    NOT NULL CHECK (role IN ('manager', 'admin')),
    is_active     INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS application (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id    INTEGER NOT NULL REFERENCES product (id) ON DELETE CASCADE,
    client_name   TEXT    NOT NULL,
    phone         TEXT    NOT NULL,
    email         TEXT    NOT NULL,
    amount        INTEGER NOT NULL,
    term          INTEGER NOT NULL,
    comment       TEXT    NOT NULL DEFAULT '',
    status        TEXT    NOT NULL DEFAULT 'new'
                  CHECK (status IN ('new', 'in_work', 'approved', 'rejected')),
    manager_id    INTEGER REFERENCES manager (id) ON DELETE SET NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS audit_log (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id INTEGER REFERENCES application (id) ON DELETE CASCADE,
    manager_id    INTEGER REFERENCES manager (id) ON DELETE SET NULL,
    action        TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_application_status ON application (status);
CREATE INDEX IF NOT EXISTS idx_application_product ON application (product_id);
"""


def init_db(db):
    """Создаёт схему в переданном соединении."""
    db.executescript(SCHEMA)
    db.commit()


def init_app(app):
    """Регистрирует обработчики жизненного цикла и создаёт БД."""
    app.teardown_appcontext(close_db)
    with app.app_context():
        database = app.config["DATABASE"]
        if database == ":memory:":
            init_db(get_db())
            return
        import os

        os.makedirs(os.path.dirname(database) or ".", exist_ok=True)
        conn = sqlite3.connect(database)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(SCHEMA)
        conn.commit()
        conn.close()
