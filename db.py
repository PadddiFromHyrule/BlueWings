from init_db import get_connection
from datetime import date

def kiste_neu(rufname, nummer, name, letzter_check=None):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT id, rufname FROM fahrzeuge")
    fahrzeug_ids = {rufname: id for id, rufname in cur.fetchall()}

    cur.execute(
        "INSERT OR IGNORE INTO kisten (fahrzeug_id, nummer, name, letzter_check) VALUES (?, ?, ?, ?)",
        (fahrzeug_ids[rufname], nummer, name, letzter_check),
    )

    conn.commit()
    conn.close()


def kiste_bearbeiten(rufname, nummer, neue_nummer, neuer_name, neuer_check=None):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT kisten.id, fahrzeuge.rufname, kisten.nummer FROM kisten JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id")
    kisten_ids = {(rufname, nummer): kisten_id for kisten_id, rufname, nummer in cur.fetchall()
    }

    cur.execute(
        """
        UPDATE kisten
        SET nummer = ?, name = ?, letzter_check = ?
        WHERE id = ?
        """,
        (neue_nummer, neuer_name, neuer_check, kisten_ids[rufname, nummer]),
    )
    
    conn.commit()
    conn.close()

def kiste_heute_gecheckt(rufname, nummer):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        UPDATE kisten
        SET letzter_check = ?
        WHERE id = (
            SELECT kisten.id
            FROM kisten
            JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id
            WHERE fahrzeuge.rufname = ? AND kisten.nummer = ?
        )
        """,
        (date.today().isoformat(), rufname, nummer),
    )

    conn.commit()
    conn.close()

def plus_eins(rufname, nummer, material):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        UPDATE material
        SET anzaahl_ist = anzahl_ist + 1
        WHERE id = (
        SELECT material.id
        FROM material
        JOIN kisten ON material.kisten_id = kisten.id
        JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id
        WHERE fahrzeuge.rufname = ? AND kisten.nummer = ? AND materail.name = ?
        )
        """,
        (rufname, nummer, material),
    )

    conn.commit()
    conn.close()


def material_neu(rufname, kisten_nummer, name, anzahl_soll, anzahl_ist, ablauf_datum, ort=None, einheit="Stück", bund=0):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT kisten.id, fahrzeuge.rufname, kisten.nummer FROM kisten JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id")
    kisten_ids = {(rufname, nummer): kisten_id for kisten_id, rufname, nummer in cur.fetchall()
    }

    cur.execute(
        "INSERT OR IGNORE INTO material (kisten_id, name, einheit, anzahl_soll, anzahl_ist, ablauf_datum, ort, bund) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
         (kisten_ids[(rufname, kisten_nummer)], name, einheit, anzahl_soll, anzahl_ist, ablauf_datum, ort, bund),
    )
    
    conn.commit()
    conn.close()

def material_bearbeiten(rufname, kisten_nummer, name, neuer_name, neue_anzahl_soll, neue_anzahl_ist, neues_ablauf_datum, neuer_ort, neue_einheit, neu_bund):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT material.id, fahrzeuge.rufname, kisten.nummer, material.name FROM material JOIN kisten ON material.kisten_id = kisten.id JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id")
    material_ids = {(rufname, nummer, name): material_id for material_id, rufname, nummer, name in cur.fetchall()
    }

    cur.execute(
        """
        UPDATE material
        SET name = ?, anzahl_soll = ?, anzahl_ist = ?, ablauf_datum = ?, ort = ?, einheit = ?, bund = ?
        WHERE id = ?
        """,
        (neuer_name, neue_anzahl_soll, neue_anzahl_ist, neues_ablauf_datum, neuer_ort, neue_einheit, neu_bund, material_ids[rufname, kisten_nummer, name]),
    )
    
    conn.commit()
    conn.close()

def feedback_neu(feedback, name=None):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "INSERT OR IGNORE INTO feedback (name, feedback) VALUES (?, ?)",
        (name, feedback),
    )

    conn.commit()
    conn.close()