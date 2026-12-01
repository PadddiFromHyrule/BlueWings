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

app = Flask(__name__)

@app.route("/")
def zeige_fahrzeuge():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT rufname FROM fahrzeuge ORDER BY rufname")
    ergebnis = cur.fetchall()
    conn.close()
    return render_template("home.html", fahrzeuge=ergebnis) 

@app.route("/<fahrzeug>", methods=["GET", "POST"])
def zeige_kisten_fahrzeug(fahrzeug):
    
    if request.method == "POST":
        nummer = request.form.get("nummer")
        name = request.form.get("name")
        letzter_check = request.form.get("letzter_check")
        if letzter_check == "":
            letzter_check = None
        kiste_neu(fahrzeug, nummer, name, letzter_check)

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""SELECT fahrzeuge.rufname, kisten.nummer, kisten.name, kisten.letzter_check 
                FROM kisten 
                JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id 
                WHERE fahrzeuge.rufname = ? 
                ORDER BY kisten.nummer""", 
                (fahrzeug,))
    ergebnis = cur.fetchall()
    conn.close()
    return render_template("kisten.html", kisten=ergebnis, fahrzeug=fahrzeug)   

@app.route("/<fahrzeug>/<kiste>", methods=["GET", "POST"])
def zeige_kisten_inhalt(fahrzeug, kiste):

    if request.method == "POST":
        rufname = fahrzeug
        nummer = kiste
        name = request.form.get("name")
        anzahl_soll = request.form.get("anzahl_soll")
        anzahl_ist = request.form.get("anzahl_ist")
        einheit = request.form.get("einheit")
        ablauf_datum = request.form.get("ablauf_datum")
        ort = request.form.get("ort")
        bund = request.form.get("bund")
        if einheit == "":
            einheit = "Stück"
        if ablauf_datum == "":
            ablauf_datum = None
        if ort == "":
            ort = None
        material_neu(rufname, nummer, name, anzahl_soll, anzahl_ist, ablauf_datum, ort, einheit, bund)


    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT fahrzeuge.rufname, kisten.nummer, material.name, material.einheit, material.anzahl_soll, material.anzahl_ist, material.ablauf_datum, material.ort, material.bund 
        FROM material 
        JOIN kisten ON material.kisten_id = kisten.id 
        JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id 
        WHERE fahrzeuge.rufname = ? AND kisten.nummer = ?
        ORDER BY material.ort""",
    (fahrzeug, kiste,))
    ergebnis = cur.fetchall()
    conn.close()
    return render_template("material.html", items=ergebnis, kiste=kiste, fahrzeug=fahrzeug)   

@app.route("/kisten", methods=["GET", "POST"])
def zeige_kisten():

    if request.method == "POST":
        rufname = request.form.get("rufname")
        nummer = request.form.get("nummer")
        name = request.form.get("name")
        letzter_check = request.form.get("letzter_check")
        if letzter_check == "":
            letzter_check = None
        kiste_neu(rufname, nummer, name, letzter_check)
 
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""SELECT fahrzeuge.rufname, kisten.nummer, kisten.name, kisten.letzter_check 
                FROM kisten 
                JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id 
                ORDER BY fahrzeuge.rufname""")
    ergebnis = cur.fetchall()
    conn.close()
    return render_template("kisten_übersicht.html", kisten=ergebnis)

@app.route("/material", methods=["GET", "POST"])
def zeige_material():

    if request.method == "POST":
        rufname = request.form.get("rufname")
        nummer = request.form.get("nummer")
        name = request.form.get("name")
        anzahl_soll = request.form.get("anzahl_soll")
        anzahl_ist = request.form.get("anzahl_ist")
        einheit = request.form.get("einheit")
        ablauf_datum = request.form.get("ablauf_datum")
        ort = request.form.get("ort")
        bund = request.form.get("bund")
        if einheit == "":
            einheit = "Stück"
        if ablauf_datum == "":
            ablauf_datum = None
        if ort == "":
            ort = None
        material_neu(rufname, nummer, name, anzahl_soll, anzahl_ist, ablauf_datum, ort, einheit, bund)


    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
    SELECT fahrzeuge.rufname, kisten.nummer, material.name, material.einheit, material.anzahl_soll, material.anzahl_ist, material.ablauf_datum, material.ort, material.bund 
    FROM material JOIN kisten ON material.kisten_id = kisten.id JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id ORDER BY fahrzeuge.rufname, kisten.nummer, material.ort""")
    ergebnis = cur.fetchall()
    conn.close()
    return render_template("material_übersicht.html", items=ergebnis, titel="Material-Übersicht")

@app.route("/material/fehlt")
def zeige_material_fehlt():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
    SELECT fahrzeuge.rufname, kisten.nummer, material.name, material.einheit, material.anzahl_soll, material.anzahl_ist, material.ablauf_datum, material.ort, material.bund 
    FROM material JOIN kisten ON material.kisten_id = kisten.id JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id WHERE material.anzahl_ist < material.anzahl_soll""")
    ergebnis = cur.fetchall()
    conn.close()
    return render_template("material_übersicht.html", items=ergebnis, titel="Fehlendes Material")


if __name__ == "__main__":
    app.run()

