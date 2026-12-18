from datetime import date
from dateutil.relativedelta import relativedelta
from flask import Flask, render_template, request, redirect, url_for, send_from_directory

from init_db import get_connection, init_db
import db
from helpers import parse_date, check_leer, parse_bund

init_db()

app = Flask(__name__)

@app.route("/")
def zeige_fahrzeuge():
    # Startseite mit Fahrzeugübersicht
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT rufname FROM fahrzeuge ORDER BY rufname")
    ergebnis = cur.fetchall()
    conn.close()
    return render_template("home.html", fahrzeuge=ergebnis) 

# Für die Web-App
@app.route("/sw.js")
def service_worker():
    return send_from_directory(".", "sw.js", mimetype="application/javascript")

@app.route("/<fahrzeug>")
def zeige_kisten_fahrzeug(fahrzeug):
    # Zeigt die Kisten auf dem Fahrzeug
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""SELECT fahrzeuge.rufname, kisten.nummer, kisten.name, kisten.letzter_check 
                FROM kisten 
                JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id 
                WHERE fahrzeuge.rufname = ? 
                ORDER BY kisten.nummer""", 
                (fahrzeug,))
    ergebnis = cur.fetchall()

    ergebnis = parse_date(ergebnis, 3)

    conn.close()
    return render_template("kisten.html", kisten=ergebnis, fahrzeug=fahrzeug)   

@app.route("/<fahrzeug>/probleme")
def zeige_fahrzeug_probleme(fahrzeug):
    # Zeigt alle abgelaufenen oder fehlenden Sachen auf dem Fahrzeug
    conn = get_connection()
    cur = conn.cursor()
    heute = date.today()
    in_3_monaten = date.today() + relativedelta(months=3)
    cur.execute("""
    SELECT fahrzeuge.rufname, kisten.nummer, material.name, material.einheit, material.anzahl_soll, material.anzahl_ist, material.ablauf_datum, material.ort, material.bund 
    FROM material JOIN kisten ON material.kisten_id = kisten.id JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id WHERE fahrzeuge.rufname = ? AND (material.anzahl_ist < material.anzahl_soll OR material.ablauf_datum < ?)""",
     (fahrzeug, heute,))
    ergebnis = cur.fetchall()

    items = parse_date(ergebnis,6)

    conn.close()
    return render_template("fahrzeug_probleme.html", fahrzeug=fahrzeug, items=items,  heute=date.today(), grenze=in_3_monaten)

@app.route("/<fahrzeug>/kiste_neu", methods=["GET", "POST"])
def kiste_anlegen(fahrzeug):
    # Neue Kiste auf einem Fahrzeug anlegen
    if request.method == "POST":
        nummer = request.form.get("nummer")
        name = request.form.get("name")
        letzter_check = check_leer(request.form.get("letzter_check"))

        db.kiste_neu(fahrzeug, nummer, name, letzter_check)

        return redirect(url_for("zeige_kisten_fahrzeug", fahrzeug=fahrzeug))
    return render_template("kiste_neu.html", fahrzeug=fahrzeug) 

@app.route("/<fahrzeug>/<kiste>/bearbeiten", methods=["GET", "POST"])
def kiste_edit(fahrzeug, kiste):
    # Daten einer Kiste bearbeiten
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
        neuer_check = check_leer(request.form.get("letzter_check"))

        db.kiste_bearbeiten(rufname, nummer, neue_nummer, neuer_name, neuer_check)

        return redirect(url_for("zeige_kisten_fahrzeug", fahrzeug=fahrzeug))
    return render_template("kiste_bearbeiten.html", fahrzeug=fahrzeug, kiste=kiste, kisten_daten=kisten_daten) 

@app.route("/<fahrzeug>/<kiste>")
def zeige_kisten_inhalt(fahrzeug, kiste):
    # Zeigt alle Materialien einer Kiste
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
    in_3_monaten = date.today() + relativedelta(months=3)
    ergebnis = cur.fetchall()

    items = parse_date(ergebnis,6)

    conn.close()
    return render_template("material.html", items=items, kiste=kiste, fahrzeug=fahrzeug, heute=date.today(), grenze=in_3_monaten)  

@app.post("/<fahrzeug>/<kiste>/heute-gecheckt")
def heute_gecheckt(fahrzeug, kiste):
    db.kiste_heute_gecheckt(fahrzeug, kiste)
    return redirect(url_for("zeige_kisten_fahrzeug", fahrzeug=fahrzeug))

@app.route("/<fahrzeug>/<kiste>/probleme")
def zeige_kisten_probleme(fahrzeug, kiste):
    # Zeigt alle abgelaufenen und fehlenden Materialien in einer Kiste
    conn = get_connection()
    cur = conn.cursor()
    heute = date.today().isoformat()
    in_3_monaten = date.today() + relativedelta(months=3)
    cur.execute("""
    SELECT fahrzeuge.rufname, kisten.nummer, material.name, material.einheit, material.anzahl_soll, material.anzahl_ist, material.ablauf_datum, material.ort, material.bund 
    FROM material JOIN kisten ON material.kisten_id = kisten.id JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id WHERE fahrzeuge.rufname = ? AND kisten.nummer = ? AND (material.anzahl_ist < material.anzahl_soll OR material.ablauf_datum < ?)""",
     (fahrzeug, kiste, heute,))
    ergebnis = cur.fetchall()

    items = parse_date(ergebnis,6)

    conn.close()
    return render_template("material_probleme.html", fahrzeug=fahrzeug, kiste=kiste, items=items, titel=f"{fahrzeug} {kiste} Probleme", heute=date.today(), grenze=in_3_monaten) 

@app.route("/<fahrzeug>/<kiste>/material_neu", methods=["GET", "POST"])
def material_anlegen(fahrzeug, kiste):
    # Neues Material in einer Kiste anlegen
    if request.method == "POST":
        rufname = fahrzeug
        nummer = kiste
        name = request.form.get("name")
        anzahl_soll = request.form.get("anzahl_soll")
        anzahl_ist = request.form.get("anzahl_ist")
        einheit = request.form.get("einheit")
        ablauf_datum = check_leer(request.form.get("ablauf_datum"))
        ort = check_leer(request.form.get("ort"))
        bund = parse_bund(request.form.get("bund"))

        if einheit == "":
            einheit = "Stück"
        db.material_neu(rufname, nummer, name, anzahl_soll, anzahl_ist, ablauf_datum, ort, einheit, bund)

        return redirect(url_for("zeige_kisten_inhalt", fahrzeug=fahrzeug, kiste=kiste))
    return render_template("material_neu.html", fahrzeug=fahrzeug, kiste=kiste) 

@app.route("/<fahrzeug>/<kiste>/<path:material>/bearbeiten", methods=["GET", "POST"])
def material_edit(fahrzeug, kiste, material):
    # Bearbeiten von einem Material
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
        neues_ablauf_datum = check_leer(request.form.get("ablauf_datum"))
        neuer_ort = check_leer(request.form.get("ort"))
        neu_bund = parse_bund(request.form.get("bund"))
        if neue_einheit == "":
            neue_einheit = "Stück"
        db.material_bearbeiten(rufname, nummer, material, neuer_name, neue_anzahl_soll, neue_anzahl_ist, neues_ablauf_datum, neuer_ort, neue_einheit, neu_bund)

        return redirect(url_for("zeige_kisten_inhalt", fahrzeug=fahrzeug, kiste=kiste))
    return render_template("material_bearbeiten.html", fahrzeug=fahrzeug, kiste=kiste, material=material, material_daten=material_daten) 

@app.route("/kisten")
def zeige_kisten():
    # Zeigt Übersicht aller Kisten
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""SELECT fahrzeuge.rufname, kisten.nummer, kisten.name, kisten.letzter_check 
                FROM kisten 
                JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id 
                ORDER BY fahrzeuge.rufname""")
    ergebnis = cur.fetchall()

    ergebnis = parse_date(ergebnis, 3)

    conn.close()
    return render_template("kisten_übersicht.html", kisten=ergebnis)

@app.route("/material")
def zeige_material():
    # Zeigt Übersicht aller Materialien
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
    SELECT fahrzeuge.rufname, kisten.nummer, material.name, material.einheit, material.anzahl_soll, material.anzahl_ist, material.ablauf_datum, material.ort, material.bund 
    FROM material JOIN kisten ON material.kisten_id = kisten.id JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id ORDER BY fahrzeuge.rufname, kisten.nummer, material.ort, material.name""")
    ergebnis = cur.fetchall()

    items = parse_date(ergebnis,6)
    in_3_monaten = date.today() + relativedelta(months=3)

    conn.close()
    return render_template("material_übersicht.html", items=items, titel="Material-Übersicht", heute=date.today(), grenze=in_3_monaten)

@app.route("/material/probleme")
def zeige_material_probleme():
    # Zeigt alle abgelaufnen oder fehlenden Materialien
    conn = get_connection()
    cur = conn.cursor()
    heute = date.today().isoformat()
    in_3_monaten = date.today() + relativedelta(months=3)
    cur.execute("""
    SELECT fahrzeuge.rufname, kisten.nummer, material.name, material.einheit, material.anzahl_soll, material.anzahl_ist, material.ablauf_datum, material.ort, material.bund 
    FROM material JOIN kisten ON material.kisten_id = kisten.id JOIN fahrzeuge ON kisten.fahrzeug_id = fahrzeuge.id WHERE material.anzahl_ist < material.anzahl_soll OR material.ablauf_datum < ?""",
     (heute,))
    ergebnis = cur.fetchall()

    items = parse_date(ergebnis,6)

    conn.close()
    return render_template("material_übersicht.html", items=items, titel="Material Probleme", heute=date.today(), grenze=in_3_monaten)

@app.route("/feedback", methods=["GET", "POST"])
def feedback_anlegen():
    # Feedback anlegen
    if request.method == "POST":
        name = check_leer(request.form.get("name"))
        feedback = request.form.get("feedback")

        db.feedback_neu(feedback, name)

        return redirect(url_for("feedback_anlegen"))
    return render_template("feedback.html") 

@app.route("/feedback_ansehen")
def zeige_feedback():
    # STabelle mit Feedback
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name, feedback FROM feedback")
    ergebnis = cur.fetchall()
    conn.close()
    return render_template("feedback_ansehen.html", feedbacks=ergebnis) 

if __name__ == "__main__":
    app.run() # host="0.0.0.0" für Netzwerk


