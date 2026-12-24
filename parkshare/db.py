"""One pooled connection per request, opened only when a request needs it."""
from contextlib import contextmanager

import mysql.connector
from flask import current_app, g
from mysql.connector import pooling


def init_app(app):
    app.extensions["db_pool"] = None
    app.teardown_appcontext(close)


def connection():
    if "db" not in g:
        app = current_app._get_current_object()
        if app.extensions["db_pool"] is None:
            app.extensions["db_pool"] = pooling.MySQLConnectionPool(
                pool_name="parkshare", pool_size=app.config.get("DB_POOL_SIZE", 8),
                host=app.config["DB_HOST"], port=app.config["DB_PORT"],
                user=app.config["DB_USER"], password=app.config["DB_PASSWORD"],
                database=app.config["DB_NAME"], charset="utf8mb4",
                collation="utf8mb4_unicode_ci", autocommit=True,
            )
        g.db = app.extensions["db_pool"].get_connection()
    return g.db


def close(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def rows(sql, params=()):
    with connection().cursor(dictionary=True) as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def row(sql, params=()):
    found = rows(sql, params)
    return found[0] if found else None


def run(sql, params=()):
    """Run a write. Returns (new row id, number of rows changed)."""
    with connection().cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.lastrowid, cursor.rowcount


@contextmanager
def transaction():
    db = connection()
    db.start_transaction()
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


DuplicateKey = mysql.connector.errors.IntegrityError
