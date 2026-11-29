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

    cur.execute("SELECT id, code FROM fahrzeug")
    fahrzeug_ids = {row["code"]: row["id"] for row in cur.fetchall()}

    # 2. Kisten und Rucksäcke anlegen
    kisten_start = [
        ("G1-K01", fahrzeug_ids["GWSAN1"], "Kiste 01 – Beatmung A"),
        ("G1-K02", fahrzeug_ids["GWSAN1"], "Kiste 02 – Infusionsstativ"),
        ("G2-K01", fahrzeug_ids["GWSAN2"], "Kiste 01 – Beatmung A"),
        ("M8-R01", fahrzeug_ids["MTW8"], "Sanitätsrucksack"),
    ]
    cur.executemany(
        """
        INSERT OR IGNORE INTO kisten (code, fahrzeug_id, name, letzter_check)
        VALUES (?, ?, ?, ?)
        """,
        [(c_code, v_id, c_name, None) for c_code, v_id, c_name in kisten_start],
    )

    cur.execute("SELECT id, code FROM kisten")
    kisten_ids = {row["code"]: row["id"] for row in cur.fetchall()}

    # 3. Start-Material idempotent einfügen (bestehende Ist-Bestände bleiben erhalten)
    items_start = [
        (kisten_ids["G1-K01"], "Beatmungsbeutel Erwachsene", "Stück", 2, 2, "2028-06-01", 1),
        (kisten_ids["G1-K01"], "Güdeltubus Set", "Set", 1, 1, None, 1),
        (kisten_ids["G1-K02"], "Infusionsstativ", "Stück", 10, 10, None, 1),
        (kisten_ids["G2-K01"], "Beatmungsbeutel Erwachsene", "Stück", 2, 2, "2026-10-01", 1),
        (kisten_ids["M8-R01"], "Verbandpäckchen groß", "Stück", 4, 4, "2029-01-20", 0),
        (kisten_ids["M8-R01"], "Einmalhandschuhe", "Paar", 10, 7, None, 0),
    ]
    cur.executemany(
        """
        INSERT OR IGNORE INTO items
            (kisten_id, name, einheit, anzahl_soll, anzahl_ist, ablauf_datum, bund)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        items_start,
    )

    conn.commit()
    conn.close()
    print(f"Datenbank bereit unter: {DB_PATH}")


if __name__ == "__main__":
    init_db()