"""
app/db.py — MySQL connection helper
"""
import mysql.connector
from flask import current_app, g


def get_db():
    """Return a per-request MySQL connection, stored on Flask's g object."""
    if 'db' not in g:
        cfg = current_app.config
        g.db = mysql.connector.connect(
            host=cfg['DB_HOST'],
            port=cfg['DB_PORT'],
            user=cfg['DB_USER'],
            password=cfg['DB_PASSWORD'],
            database=cfg['DB_NAME'],
            autocommit=False
        )
    return g.db


def close_db(e=None):
    db = g.pop('db', None)
    if db is not None and db.is_connected():
        db.close()


def query(sql: str, params=None, fetchone=False, fetchall=False, commit=False):
    """
    Convenience wrapper around get_db().
    Returns rows, lastrowid, or None depending on flags.
    """
    conn   = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(sql, params or ())
    result = None
    if fetchone:
        result = cursor.fetchone()
    elif fetchall:
        result = cursor.fetchall()
    if commit:
        conn.commit()
        result = cursor.lastrowid
    cursor.close()
    return result
