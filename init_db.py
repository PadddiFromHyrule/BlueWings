import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "gwsan.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS fahrzeug (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS kisten (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            fahrzeug_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            letzter_check TEXT,
            FOREIGN KEY (fahrzeug_id) REFERENCES fahrzeug(id) ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kisten_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            einheit TEXT NOT NULL DEFAULT 'Stück',
            anzahl_soll INTEGER NOT NULL CHECK (anzahl_soll >= 0),
            anzahl_ist INTEGER NOT NULL CHECK (anzahl_ist >= 0),
            ablauf_datum TEXT,
            bund INTEGER NOT NULL DEFAULT 0 CHECK (bund IN (0, 1)),
            UNIQUE (kisten_id, name),
            FOREIGN KEY (kisten_id) REFERENCES kisten(id) ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS check_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            zeitstempel TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            helfer TEXT,
            kisten_id INTEGER NOT NULL,
            item_id INTEGER,
            alt_ist INTEGER,
            neu_ist INTEGER,
            notiz TEXT,
            FOREIGN KEY (kisten_id) REFERENCES kisten(id) ON DELETE CASCADE,
            FOREIGN KEY (item_id) REFERENCES items(id) ON DELETE SET NULL
        )
    """)

    # 1. Fahrzeuge anlegen
    fahrzeuge = [
        ("GWSAN1", "49-96-1"),
        ("GWSAN2", "49-96-12"),
        ("MTW8", "49-17-8"),
        ("ELW1", "49-11-1"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO fahrzeug (code, name) VALUES (?, ?)",
        fahrzeuge,
    )

    conn.commit()
    conn.close()
    print(f"Datenbank bereit unter: {DB_PATH}")


if __name__ == "__main__":
    init_db()