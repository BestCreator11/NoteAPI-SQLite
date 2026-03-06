import sqlite3
from typing import Optional, List, Dict
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "notes.db")


def _get_conn():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
    except Exception:
        # некоторые старые Windows сборки sqlite не позволяют менять режим — игнорируем
        pass
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def _has_column(table: str, column: str) -> bool:
    conn = _get_conn()
    try:
        cur = conn.execute(f"PRAGMA table_info({table});")
        cols = [row[1] for row in cur.fetchall()]  # name is at index 1
        return column in cols
    finally:
        conn.close()


def init_db():
    """
    Создаёт таблицу notes, если её нет.
    Если таблица существует, но нет колонки created_at — добавляет её и заполняет для старых записей.
    """
    conn = _get_conn()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL
            );
            """
        )
        conn.commit()

        if not _has_column("notes", "created_at"):
            # Добавляем колонку created_at с дефолтом; затем заполним существующие записи
            conn.execute("ALTER TABLE notes ADD COLUMN created_at DATETIME DEFAULT CURRENT_TIMESTAMP;")
            conn.execute("UPDATE notes SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL;")
            conn.commit()
    finally:
        conn.close()


def get_all_notes() -> List[Dict]:
    conn = _get_conn()
    try:
        if _has_column("notes", "created_at"):
            cur = conn.execute("SELECT id, content, created_at FROM notes ORDER BY created_at DESC;")
        else:
            cur = conn.execute("SELECT id, content FROM notes ORDER BY id DESC;")
        rows = cur.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def add_note(content: str) -> int:
    conn = _get_conn()
    try:
        cur = conn.execute("INSERT INTO notes (content) VALUES (?);", (content,))
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def get_note(note_id: int) -> Optional[Dict]:
    conn = _get_conn()
    try:
        if _has_column("notes", "created_at"):
            cur = conn.execute("SELECT id, content, created_at FROM notes WHERE id = ?;", (note_id,))
        else:
            cur = conn.execute("SELECT id, content FROM notes WHERE id = ?;", (note_id,))
        row = cur.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def update_note(note_id: int, content: str) -> bool:
    conn = _get_conn()
    try:
        cur = conn.execute("UPDATE notes SET content = ? WHERE id = ?;", (content, note_id))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def delete_note(note_id: int) -> bool:
    conn = _get_conn()
    try:
        cur = conn.execute("DELETE FROM notes WHERE id = ?;", (note_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()