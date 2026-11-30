import sqlite3
import pandas as pd
import datetime as dt
from pathlib import Path
from flask import Flask, render_template, request

from init_db import get_connection

DB_PATH = Path(__file__).parent / "gwsan.db"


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

def material_neu(rufname, kisten_nummer, name, anzahl_soll, anzahl_ist, ablauf_datum, einheit="Stück", bund=0):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT kisten.id, fahrzeuge.rufname, kisten.nummer FROM kisten JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id")
    kisten_ids = {(rufname, nummer): kisten_id for kisten_id, rufname, nummer in cur.fetchall()
    }

    cur.execute(
        "INSERT OR IGNORE INTO material (kisten_id, name, einheit, anzahl_soll, anzahl_ist, ablauf_datum, bund) VALUES (?, ?, ?, ?, ?, ?, ?)",
         (kisten_ids[(rufname, kisten_nummer)], name, einheit, anzahl_soll, anzahl_ist, ablauf_datum, bund),
    )
    
    conn.commit()
    conn.close()

kiste_neu("49-17-8", "AED", "AED")
material_neu("49-17-8", "R1", "Kompresse 10 x 10 cm", 1, 1, dt.date(2026,11,15))

app = Flask(__name__)

@app.route("/")
def zeige_fahrzeuge():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT rufname FROM fahrzeuge")
    ergebnis = cur.fetchall()
    conn.close()
    return ergebnis

@app.route("/<fahrzeug>/kisten")
def zeige_kisten_fahrzeug(fahrzeug):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT fahrzeuge.rufname, kisten.nummer, kisten.name, kisten.letzter_check FROM kisten JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id WHERE fahrzeuge.rufname = ?", (fahrzeug,))
    ergebnis = cur.fetchall()
    conn.close()
    return render_template("kisten.html", kisten=ergebnis, fahrzeug=fahrzeug)   

@app.route("/kisten")
def zeige_kisten():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT fahrzeuge.rufname, kisten.nummer, kisten.name, kisten.letzter_check FROM kisten JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id")
    ergebnis = cur.fetchall()
    conn.close()
    return ergebnis

@app.route("/<fahrzeug>/<kiste>")
def zeige_kisten_inhalt(fahrzeug, kiste):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
    SELECT fahrzeuge.rufname, kisten.nummer, material.name, material.einheit, material.anzahl_soll, material.anzahl_ist, material.ablauf_datum, material.bund 
    FROM material JOIN kisten ON material.kisten_id = kisten.id JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id WHERE fahrzeuge.rufname = ? AND kisten.nummer = ?""",
    (fahrzeug, kiste,))
    ergebnis = cur.fetchall()
    conn.close()
    return ergebnis   

@app.route("/material")
def zeige_material():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
    SELECT fahrzeuge.rufname, kisten.nummer, material.name, material.einheit, material.anzahl_soll, material.anzahl_ist, material.ablauf_datum, material.bund 
    FROM material JOIN kisten ON material.kisten_id = kisten.id JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id""")
    ergebnis = cur.fetchall()
    conn.close()
    return ergebnis


@app.route("/hello")
def hello():
    name = request.args.get("name", "Flask")
    return f"Hello, {name}!"

print(zeige_kisten())
kisten = pd.DataFrame(zeige_kisten(),columns=['Rufname', 'Kisten-Nummer', 'Kisten-Name', 'Letzter Check'])
print(kisten)

if __name__ == "__main__":
    app.run()

