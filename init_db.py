import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "gwsan.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    # Bei gelöschtem Fahrzeug oder Kiste, Inhalte löschen (ON DELETE CASCADE)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    conn = get_connection()
    cur = conn.cursor()


    cur.execute("""
        CREATE TABLE IF NOT EXISTS fahrzeuge (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rufname TEXT UNIQUE NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS kisten (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fahrzeug_id INTEGER NOT NULL,
            nummer TEXT NOT NULL,
            name TEXT NOT NULL,
            letzter_check TEXT,
            UNIQUE (fahrzeug_id, nummer),
            FOREIGN KEY (fahrzeug_id) REFERENCES fahrzeuge(id) ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS material (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kisten_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            einheit TEXT NOT NULL DEFAULT 'Stück',
            anzahl_soll INTEGER NOT NULL CHECK (anzahl_soll >= 0),
            anzahl_ist INTEGER NOT NULL CHECK (anzahl_ist >= 0),
            ablauf_datum TEXT,
            ort TEXT,
            bund INTEGER NOT NULL CHECK (bund IN (0, 1)),
            UNIQUE (kisten_id, name),
            FOREIGN KEY (kisten_id) REFERENCES kisten(id) ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            feedback TEXT NOT NULL
        )
    """)

    # Fahrzeuge anlegen
    fahrzeuge = [
        ("49-96-1",),
        ("49-96-2",),
        ("49-17-8",),
        ("49-11-1",),
    ]

    cur.executemany(
        "INSERT OR IGNORE INTO fahrzeuge (rufname) VALUES (?)",
        fahrzeuge,
    )

    # Beispiel Kisten anlegen
    cur.execute("SELECT id, rufname FROM fahrzeuge")
    fahrzeug_ids = {rufname: id for id, rufname in cur.fetchall()}

    kisten = [
        (fahrzeug_ids["49-96-1"], "K01", "Beatmung A", None),
        (fahrzeug_ids["49-96-1"], "K02", "Infusionsstative", None),
        (fahrzeug_ids["49-96-2"], "K01", "Beatmung A", None),
        (fahrzeug_ids["49-96-2"], "K02", "Infusionsstative", None),
        (fahrzeug_ids["49-17-8"], "R1", "San-Rucksack", None),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO kisten (fahrzeug_id, nummer, name, letzter_check) VALUES (?, ?, ?, ?)",
        kisten,
    )

    # Beispiel Material Anlegen
    cur.execute("SELECT kisten.id, fahrzeuge.rufname, kisten.nummer FROM kisten JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id")
    kisten_ids = {(rufname, nummer): kisten_id for kisten_id, rufname, nummer in cur.fetchall()
    }

    items = [
        (kisten_ids[("49-96-1", "K02")], "Infusionsstativ", "Stück", 10, 10, None, 1),
        (kisten_ids[("49-96-2", "K02")], "Infusionsstativ", "Stück", 10, 10, None, 1),
    ]

    cur.executemany(
        "INSERT OR IGNORE INTO material (kisten_id, name, einheit, anzahl_soll, anzahl_ist, ablauf_datum, bund) VALUES (?, ?, ?, ?, ?, ?, ?)",
        items,
    )

    conn.commit()
    conn.close()
    print(f"Datenbank bereit unter: {DB_PATH}")

if __name__ == "__main__":
    init_db()