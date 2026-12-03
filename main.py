from datetime import datetime, date
from pathlib import Path
from urllib.parse import quote, unquote
from flask import Flask, render_template, request, redirect, url_for

from init_db import get_connection, init_db

DB_PATH = Path(__file__).parent / "gwsan.db"

init_db()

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

app = Flask(__name__)

@app.route("/")
def zeige_fahrzeuge():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT rufname FROM fahrzeuge ORDER BY rufname")
    ergebnis = cur.fetchall()
    conn.close()
    return render_template("home.html", fahrzeuge=ergebnis) 

@app.route("/<fahrzeug>")
def zeige_kisten_fahrzeug(fahrzeug):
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

@app.route("/<fahrzeug>/kiste_neu", methods=["GET", "POST"])
def kiste_anlegen(fahrzeug):
    
    if request.method == "POST":
        nummer = request.form.get("nummer")
        name = request.form.get("name")
        letzter_check = request.form.get("letzter_check")
        if letzter_check == "":
            letzter_check = None
        kiste_neu(fahrzeug, nummer, name, letzter_check)

        return redirect(url_for("zeige_kisten_fahrzeug", fahrzeug=fahrzeug))
    return render_template("kiste_neu.html", fahrzeug=fahrzeug) 

@app.route("/<fahrzeug>/<kiste>/bearbeiten", methods=["GET", "POST"])
def kiste_edit(fahrzeug, kiste):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT kisten.nummer, kisten.name, kisten.letzter_check
        FROM kisten
        JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id
        WHERE fahrzeuge.rufname = ? AND kisten.nummer = ?
        """,
        (fahrzeug, kiste),
    )
    kisten_daten = cur.fetchone()
    conn.close()

    if request.method == "POST":
        rufname = fahrzeug
        nummer = kiste
        neue_nummer = request.form.get("nummer")
        neuer_name = request.form.get("name")
        neuer_check = request.form.get("letzter_check")
        if neuer_check == "":
            neuer_check = None
        kiste_bearbeiten(rufname, nummer, neue_nummer, neuer_name, neuer_check)

        return redirect(url_for("zeige_kisten_fahrzeug", fahrzeug=fahrzeug))
    return render_template("kiste_bearbeiten.html", fahrzeug=fahrzeug, kiste=kiste, kisten_daten=kisten_daten) 

@app.route("/<fahrzeug>/<kiste>")
def zeige_kisten_inhalt(fahrzeug, kiste):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT fahrzeuge.rufname, kisten.nummer, material.name, material.einheit, material.anzahl_soll, material.anzahl_ist, material.ablauf_datum, material.ort, material.bund 
        FROM material 
        JOIN kisten ON material.kisten_id = kisten.id 
        JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id 
        WHERE fahrzeuge.rufname = ? AND kisten.nummer = ?
        ORDER BY material.ort, material.name""",
    (fahrzeug, kiste,))
    ergebnis = cur.fetchall()
    
    # Datum für Vergleich in Datumsformat umwandeln
    items = []
    for element in ergebnis:
        element = list(element)
        if element[6] is not None:
            element[6] = datetime.strptime(element[6], "%Y-%m-%d").date()
        items.append(element)
    conn.close()
    return render_template("material.html", items=items, kiste=kiste, fahrzeug=fahrzeug, heute=date.today())   

@app.route("/<fahrzeug>/<kiste>/material_neu", methods=["GET", "POST"])
def material_anlegen(fahrzeug, kiste):
    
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
        if bund == "on":
            bund = 1
        else:
            bund = 0
        if einheit == "":
            einheit = "Stück"
        if ablauf_datum == "":
            ablauf_datum = None
        if ort == "":
            ort = None
        material_neu(rufname, nummer, name, anzahl_soll, anzahl_ist, ablauf_datum, ort, einheit, bund)

        return redirect(url_for("zeige_kisten_inhalt", fahrzeug=fahrzeug, kiste=kiste))
    return render_template("material_neu.html", fahrzeug=fahrzeug, kiste=kiste) 

@app.route("/<fahrzeug>/<kiste>/<path:material>/bearbeiten", methods=["GET", "POST"])
def material_edit(fahrzeug, kiste, material):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT material.name, material.einheit, material.anzahl_soll, material.anzahl_ist, material.ablauf_datum, material.ort, material.bund 
        FROM material 
        JOIN kisten ON material.kisten_id = kisten.id 
        JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id 
        WHERE fahrzeuge.rufname = ? AND kisten.nummer = ? AND material.name = ?
        """,
        (fahrzeug, kiste, material),
    )
    material_daten = cur.fetchone()
    conn.close()

    if request.method == "POST":
        rufname = fahrzeug
        nummer = kiste
        neuer_name = request.form.get("name")
        neue_anzahl_soll = request.form.get("anzahl_soll")
        neue_anzahl_ist = request.form.get("anzahl_ist")
        neue_einheit = request.form.get("einheit")
        neues_ablauf_datum = request.form.get("ablauf_datum")
        neuer_ort = request.form.get("ort")
        neu_bund = request.form.get("bund")
        if neu_bund == "on":
            neu_bund = 1
        else:
            neu_bund = 0
        if neue_einheit == "":
            neue_einheit = "Stück"
        if neues_ablauf_datum == "":
            neues_ablauf_datum = None
        if neuer_ort == "" or neuer_ort == "None":
            neuer_ort = None
        material_bearbeiten(rufname, nummer, material, neuer_name, neue_anzahl_soll, neue_anzahl_ist, neues_ablauf_datum, neuer_ort, neue_einheit, neu_bund)

        return redirect(url_for("zeige_kisten_inhalt", fahrzeug=fahrzeug, kiste=kiste))
    return render_template("material_bearbeiten.html", fahrzeug=fahrzeug, kiste=kiste, material=material, material_daten=material_daten) 

@app.route("/kisten")
def zeige_kisten():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""SELECT fahrzeuge.rufname, kisten.nummer, kisten.name, kisten.letzter_check 
                FROM kisten 
                JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id 
                ORDER BY fahrzeuge.rufname""")
    ergebnis = cur.fetchall()
    conn.close()
    return render_template("kisten_übersicht.html", kisten=ergebnis)

@app.route("/material")
def zeige_material():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
    SELECT fahrzeuge.rufname, kisten.nummer, material.name, material.einheit, material.anzahl_soll, material.anzahl_ist, material.ablauf_datum, material.ort, material.bund 
    FROM material JOIN kisten ON material.kisten_id = kisten.id JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id ORDER BY fahrzeuge.rufname, kisten.nummer, material.ort, material.name""")
    ergebnis = cur.fetchall()
        # Datum für Vergleich in Datumsformat umwandeln
    items = []
    for element in ergebnis:
        element = list(element)
        if element[6] is not None:
            element[6] = datetime.strptime(element[6], "%Y-%m-%d").date()
        items.append(element)
    conn.close()
    return render_template("material_übersicht.html", items=items, titel="Material-Übersicht", heute=date.today())

@app.route("/material/probleme")
def zeige_material_probleme():
    conn = get_connection()
    cur = conn.cursor()
    heute = date.today().isoformat()
    cur.execute("""
    SELECT fahrzeuge.rufname, kisten.nummer, material.name, material.einheit, material.anzahl_soll, material.anzahl_ist, material.ablauf_datum, material.ort, material.bund 
    FROM material JOIN kisten ON material.kisten_id = kisten.id JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id WHERE material.anzahl_ist < material.anzahl_soll OR material.ablauf_datum < ?""",
     (heute,))
    ergebnis = cur.fetchall()
        # Datum für Vergleich in Datumsformat umwandeln
    items = []
    for element in ergebnis:
        element = list(element)
        if element[6] is not None:
            element[6] = datetime.strptime(element[6], "%Y-%m-%d").date()
        items.append(element)
    conn.close()
    return render_template("material_übersicht.html", items=items, titel="Material Probleme", heute=date.today())

if __name__ == "__main__":
    app.run()


