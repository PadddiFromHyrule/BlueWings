import sqlite3
from datetime import date, datetime, timedelta
from flask import Flask, redirect, render_template_string, request, url_for

from init_db import get_connection, init_db

app = Flask(__name__)
init_db()

BASE_HTML = """
<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{ title }} – Materialcheck</title>
  <style>
    :root {
      --bg: #f4f6f8;
      --card: #ffffff;
      --text: #182026;
      --muted: #5c6b78;
      --border: #dce3e8;
      --accent: #0f52ba;
      --ok: #1b7f4b;
      --warn: #b45309;
      --bad: #b91c1c;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.4;
    }
    header {
      background: var(--card);
      border-bottom: 1px solid var(--border);
      padding: 12px 16px;
      position: sticky;
      top: 0;
      z-index: 10;
    }
    header a {
      color: var(--accent);
      text-decoration: none;
      font-weight: 600;
      margin-right: 12px;
    }
    main {
      max-width: 900px;
      margin: 16px auto;
      padding: 0 14px 40px;
    }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px;
      margin-bottom: 12px;
    }
    details.fahrzeug-box summary {
      list-style: none;
      cursor: pointer;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      user-select: none;
    }
    details.fahrzeug-box summary::-webkit-details-marker {
      display: none;
    }
    details.fahrzeug-box summary .f-title::before {
      content: "▸ ";
      color: var(--muted);
      display: inline-block;
      transition: transform 0.15s ease;
    }
    details.fahrzeug-box[open] summary .f-title::before {
      transform: rotate(90deg);
    }
    .f-content {
      margin-top: 10px;
      padding-top: 10px;
      border-top: 1px solid var(--border);
    }
    .row-between {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }
    .badge {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
    }
    .b-ok { background: #dcfce7; color: var(--ok); }
    .b-warn { background: #fef3c7; color: var(--warn); }
    .b-bad { background: #fee2e2; color: var(--bad); }
    .b-bund { background: #e0e7ff; color: #1e3a8a; }
    .btn {
      display: inline-block;
      background: var(--accent);
      color: #fff;
      border: none;
      border-radius: 8px;
      padding: 8px 12px;
      font-size: 14px;
      font-weight: 600;
      text-decoration: none;
      cursor: pointer;
    }
    .btn-sm { padding: 5px 10px; font-size: 13px; }
    .btn-sec { background: #e2e8f0; color: #0f172a; }
    input[type="text"], input[type="number"], select {
      padding: 7px 9px;
      border: 1px solid var(--border);
      border-radius: 6px;
      font-size: 14px;
      background: #fff;
      color: var(--text);
    }
    .form-grid {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      align-items: center;
      margin-top: 8px;
    }
    .muted { color: var(--muted); font-size: 13px; }
    .item-controls {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      margin-top: 8px;
    }
    a.kiste-link {
      color: inherit;
      text-decoration: none;
      display: block;
    }
  </style>
</head>
<body>
  <header>
    <a href="{{ url_for('index') }}">Fahrzeuge &amp; Kisten</a>
    <a href="{{ url_for('probleme') }}">Fehlbestände &amp; MHD</a>
    <a href="{{ url_for('log_view') }}">Protokoll</a>
  </header>
  <main>
    {% if error_msg %}
      <div class="card" style="border-color: var(--bad); background: #fef2f2; color: var(--bad);">
        <strong>Hinweis:</strong> {{ error_msg }}
      </div>
    {% endif %}
    {{ content | safe }}
  </main>
</body>
</html>
"""

INDEX_TPL = """
<div class="card">
  <strong>Neue Kiste / neuen Rucksack anlegen</strong>
  <form method="post" action="{{ url_for('kiste_neu') }}" class="form-grid">
    <select name="fahrzeug_id" required>
      {% for f in fahrzeuge %}
        <option value="{{ f.id }}">{{ f.code }} ({{ f.name }})</option>
      {% endfor %}
    </select>
    <input type="text" name="code" placeholder="Code (z. B. G1-K03)" required style="width:150px;">
    <input type="text" name="name" placeholder="Bezeichnung (z. B. Kiste 03 – Trauma)" required style="min-width:220px;flex:1;">
    <button type="submit" class="btn">Kiste anlegen</button>
  </form>
</div>

{% for f in fahrzeuge %}
  <details class="card fahrzeug-box">
    <summary>
      <div class="f-title">
        <strong>{{ f.code }}</strong>
        <span class="muted">({{ f.name }} · {{ kisten_by_f[f.id] | length }} Kisten)</span>
      </div>
      <span class="badge {{ 'b-bad' if f.fehlbestaende > 0 else 'b-ok' }}">
        {{ 'Fehlbestand: ' ~ f.fehlbestaende if f.fehlbestaende > 0 else 'Bestand OK' }}
      </span>
    </summary>
    <div class="f-content">
      {% if not kisten_by_f[f.id] %}
        <div class="muted">Noch keine Kisten zugeordnet.</div>
      {% endif %}
      {% for k in kisten_by_f[f.id] %}
        <a class="kiste-link" href="{{ url_for('kiste_detail', code=k.code) }}">
          <div class="row-between" style="padding: 6px 0;">
            <div>
              <strong>{{ k.code }}</strong> – {{ k.name }}<br>
              <span class="muted">Letzter Check: {{ k.letzter_check or 'noch keiner' }}</span>
            </div>
            <div>
              {% if k.fehlend > 0 %}
                <span class="badge b-bad">{{ k.fehlend }} offen</span>
              {% else %}
                <span class="badge b-ok">OK</span>
              {% endif %}
            </div>
          </div>
        </a>
      {% endfor %}
    </div>
  </details>
{% endfor %}
"""

KISTE_TPL = """
<div class="card">
  <div class="row-between">
    <div>
      <h2 style="margin:0;">{{ kiste.code }} – {{ kiste.name }}</h2>
      <div class="muted">Fahrzeug: {{ kiste.fahrzeug_code }} ({{ kiste.fahrzeug_name }}) · Letzter Check: {{ kiste.letzter_check or 'noch keiner' }}</div>
    </div>
  </div>
  <form method="post" action="{{ url_for('check_abschliessen', code=kiste.code) }}" style="margin-top:12px;">
    <div class="item-controls">
      <input type="text" name="helfer" placeholder="Name / Kürzel Helfer" required>
      <input type="text" name="notiz" placeholder="Optionale Notiz">
      <button type="submit" class="btn">Check abschließen</button>
    </div>
  </form>
</div>

<div class="card">
  <strong>Neues Material zur Kiste hinzufügen</strong>
  <form method="post" action="{{ url_for('item_neu', code=kiste.code) }}" class="form-grid">
    <input type="text" name="name" placeholder="Materialbezeichnung" required style="min-width:200px;flex:1;">
    <input type="text" name="einheit" value="Stück" placeholder="Einheit" required style="width:95px;">
    <label class="muted">Soll:
      <input type="number" name="anzahl_soll" min="0" value="1" required style="width:75px;">
    </label>
    <label class="muted">Ist:
      <input type="number" name="anzahl_ist" min="0" value="1" required style="width:75px;">
    </label>
    <label class="muted">MHD:
      <input type="text" name="ablauf_datum" placeholder="TT/MM/JJJJ" pattern="\d{2}/\d{2}/\d{4}" style="width:115px;">
    </label>
    <label class="muted" style="display:flex;align-items:center;gap:4px;">
      <input type="checkbox" name="bund" value="1"> Bund
    </label>
    <button type="submit" class="btn">Material hinzufügen</button>
  </form>
</div>

{% if not items %}
  <div class="card"><span class="muted">Noch kein Material in dieser Kiste hinterlegt.</span></div>
{% endif %}

{% for item in items %}
  <div class="card">
    <div class="row-between">
      <div>
        <strong>{{ item.name }}</strong>
        {% if item.bund == 1 %}<span class="badge b-bund">Bund</span>{% endif %}
        <div class="muted">
          Soll: <strong>{{ item.anzahl_soll }}</strong> {{ item.einheit }} ·
          Ist: <strong>{{ item.anzahl_ist }}</strong> {{ item.einheit }}
          {% if item.mhd_anzeige %}· MHD: <strong>{{ item.mhd_anzeige }}</strong>{% else %}· MHD: keins{% endif %}
        </div>
      </div>
      <div>
        {% if item.anzahl_ist < item.anzahl_soll %}
          <span class="badge b-bad">Fehlt: {{ item.anzahl_soll - item.anzahl_ist }}</span>
        {% elif item.anzahl_ist > item.anzahl_soll %}
          <span class="badge b-warn">Überbestand: +{{ item.anzahl_ist - item.anzahl_soll }}</span>
        {% else %}
          <span class="badge b-ok">Soll erreicht</span>
        {% endif %}
        {% if item.mhd_status == 'expired' %}
          <span class="badge b-bad">Abgelaufen</span>
        {% elif item.mhd_status == 'soon' %}
          <span class="badge b-warn">MHD &lt;= 90 Tage</span>
        {% endif %}
      </div>
    </div>

    <form method="post" action="{{ url_for('item_update', item_id=item.id) }}" class="item-controls">
      <input type="text" name="helfer" placeholder="Helfer (optional)" style="width:150px;">
      <button type="submit" name="delta" value="-1" class="btn btn-sm btn-sec">-1</button>
      <button type="submit" name="delta" value="1" class="btn btn-sm btn-sec">+1</button>
      <label class="muted">Ist:
        <input type="number" name="anzahl_ist" min="0" value="{{ item.anzahl_ist }}" style="width:75px;">
      </label>
      <label class="muted">MHD:
        <input type="text" name="ablauf_datum" value="{{ item.mhd_anzeige or '' }}" placeholder="TT/MM/JJJJ" pattern="\d{2}/\d{2}/\d{4}" style="width:115px;">
      </label>
      <button type="submit" name="action" value="set" class="btn btn-sm">Speichern</button>
    </form>
  </div>
{% endfor %}
"""

PROBLEME_TPL = """
<div class="card">
  <h2 style="margin:0 0 6px;">Fehlbestände &amp; Mindesthaltbarkeit</h2>
  <div class="muted">Zeigt Artikel mit Ist &lt; Soll oder abgelaufenem / in max. 90 Tagen ablaufendem MHD.</div>
</div>
{% if not rows %}
  <div class="card">Aktuell keine Fehlbestände oder kritischen Ablaufdaten.</div>
{% endif %}
{% for r in rows %}
  <div class="card">
    <div class="row-between">
      <div>
        <a href="{{ url_for('kiste_detail', code=r.kiste_code) }}"><strong>{{ r.kiste_code }}</strong></a>
        ({{ r.fahrzeug_code }}) – <strong>{{ r.name }}</strong>
        <div class="muted">Ist: {{ r.anzahl_ist }} / Soll: {{ r.anzahl_soll }} {{ r.einheit }} · MHD: {{ r.mhd_anzeige or '-' }}</div>
      </div>
      <div>
        {% if r.anzahl_ist < r.anzahl_soll %}
          <span class="badge b-bad">Fehlt: {{ r.anzahl_soll - r.anzahl_ist }}</span>
        {% endif %}
        {% if r.mhd_status == 'expired' %}
          <span class="badge b-bad">Abgelaufen</span>
        {% elif r.mhd_status == 'soon' %}
          <span class="badge b-warn">MHD &lt;= 90 Tage</span>
        {% endif %}
      </div>
    </div>
  </div>
{% endfor %}
"""

LOG_TPL = """
<div class="card">
  <h2 style="margin:0;">Check- &amp; Änderungsprotokoll (letzte 50)</h2>
</div>
{% for e in entries %}
  <div class="card">
    <div class="muted">{{ e.zeitstempel }} · Helfer: <strong>{{ e.helfer or 'unbekannt' }}</strong> · Kiste: <strong>{{ e.kiste_code }}</strong></div>
    <div>
      {% if e.item_name and e.alt_ist is not none and e.neu_ist is not none %}
        {{ e.item_name }}: Ist {{ e.alt_ist }} &rarr; {{ e.neu_ist }}
      {% endif %}
      {% if e.notiz %}
        <div><em>{{ e.notiz }}</em></div>
      {% endif %}
    </div>
  </div>
{% endfor %}
"""


def parse_mhd_to_iso(raw_value: str | None) -> tuple[str | None, bool]:
    """Wandelt Eingaben (TT/MM/JJJJ, TT.MM.JJJJ oder YYYY-MM-DD) in ISO YYYY-MM-DD um."""
    val = (raw_value or "").strip()
    if not val:
        return None, True
    for fmt in ("%d/%m/%Y", "%d.%m.%Y", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(val, fmt).date()
            return dt.isoformat(), True
        except ValueError:
            continue
    return None, False


def format_mhd_anzeige(ablauf_datum: str | None) -> str | None:
    """Formatiert ein gespeichertes Datum als TT/MM/JJJJ."""
    if not ablauf_datum:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y"):
        try:
            dt = datetime.strptime(ablauf_datum, fmt).date()
            return dt.strftime("%d/%m/%Y")
        except ValueError:
            continue
    return ablauf_datum


def mhd_status(ablauf_datum: str | None) -> str:
    if not ablauf_datum:
        return "none"
    iso_val, ok = parse_mhd_to_iso(ablauf_datum)
    if not ok or not iso_val:
        return "none"
    mhd = date.fromisoformat(iso_val)
    heute = date.today()
    if mhd < heute:
        return "expired"
    if mhd <= heute + timedelta(days=90):
        return "soon"
    return "ok"


def render_page(title: str, body_html: str, error_msg: str | None = None) -> str:
    return render_template_string(BASE_HTML, title=title, content=body_html, error_msg=error_msg)


def _render_index(error_msg: str | None = None) -> str:
    conn = get_connection()
    fahrzeuge = [dict(r) for r in conn.execute("SELECT id, code, name FROM fahrzeug ORDER BY id")]
    kisten_rows = conn.execute("""
        SELECT
            k.id, k.code, k.fahrzeug_id, k.name, k.letzter_check,
            COALESCE(SUM(CASE WHEN i.anzahl_ist < i.anzahl_soll THEN 1 ELSE 0 END), 0) AS fehlend
        FROM kisten k
        LEFT JOIN items i ON i.kisten_id = k.id
        GROUP BY k.id
        ORDER BY k.code
    """).fetchall()
    conn.close()

    kisten_by_f: dict[int, list[dict]] = {f["id"]: [] for f in fahrzeuge}
    fehl_by_f: dict[int, int] = {f["id"]: 0 for f in fahrzeuge}
    for k in kisten_rows:
        kd = dict(k)
        kisten_by_f[kd["fahrzeug_id"]].append(kd)
        fehl_by_f[kd["fahrzeug_id"]] += kd["fehlend"]

    for f in fahrzeuge:
        f["fehlbestaende"] = fehl_by_f[f["id"]]

    body = render_template_string(INDEX_TPL, fahrzeuge=fahrzeuge, kisten_by_f=kisten_by_f)
    return render_page("Übersicht", body, error_msg=error_msg)


def _render_kiste(code: str, error_msg: str | None = None):
    conn = get_connection()
    kiste = conn.execute("""
        SELECT k.id, k.code, k.name, k.letzter_check, f.code AS fahrzeug_code, f.name AS fahrzeug_name
        FROM kisten k
        JOIN fahrzeug f ON f.id = k.fahrzeug_id
        WHERE k.code = ?
    """, (code,)).fetchone()
    if not kiste:
        conn.close()
        return "Kiste nicht gefunden", 404

    raw_items = conn.execute("""
        SELECT id, kisten_id, name, einheit, anzahl_soll, anzahl_ist, ablauf_datum, bund
        FROM items
        WHERE kisten_id = ?
        ORDER BY id
    """, (kiste["id"],)).fetchall()
    conn.close()

    items = []
    for r in raw_items:
        d = dict(r)
        d["mhd_status"] = mhd_status(d["ablauf_datum"])
        d["mhd_anzeige"] = format_mhd_anzeige(d["ablauf_datum"])
        items.append(d)

    body = render_template_string(KISTE_TPL, kiste=dict(kiste), items=items)
    return render_page(kiste["code"], body, error_msg=error_msg)


@app.route("/")
def index():
    return _render_index()


@app.route("/kiste/neu", methods=["POST"])
def kiste_neu():
    fahrzeug_id = int(request.form.get("fahrzeug_id", "0"))
    code = (request.form.get("code") or "").strip().upper()
    name = (request.form.get("name") or "").strip()

    if not code or not name or fahrzeug_id <= 0:
        return _render_index("Bitte Fahrzeug, Code und Bezeichnung ausfüllen.")

    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO kisten (code, fahrzeug_id, name, letzter_check) VALUES (?, ?, ?, NULL)",
            (code, fahrzeug_id, name),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return _render_index(f"Der Kisten-Code '{code}' existiert bereits.")
    conn.close()
    return redirect(url_for("kiste_detail", code=code))


@app.route("/kiste/<code>")
def kiste_detail(code: str):
    return _render_kiste(code)


@app.route("/kiste/<code>/item/neu", methods=["POST"])
def item_neu(code: str):
    name = (request.form.get("name") or "").strip()
    einheit = (request.form.get("einheit") or "Stück").strip() or "Stück"
    anzahl_soll = max(0, int(request.form.get("anzahl_soll", "0")))
    anzahl_ist = max(0, int(request.form.get("anzahl_ist", "0")))
    ablauf_datum, mhd_ok = parse_mhd_to_iso(request.form.get("ablauf_datum"))
    bund = 1 if request.form.get("bund") == "1" else 0

    if not mhd_ok:
        return _render_kiste(code, "Ungültiges MHD-Datum. Bitte TT/MM/JJJJ verwenden (z. B. 01/06/2028).")

    if not name:
        return _render_kiste(code, "Bitte eine Materialbezeichnung angeben.")

    conn = get_connection()
    kiste = conn.execute("SELECT id FROM kisten WHERE code = ?", (code,)).fetchone()
    if not kiste:
        conn.close()
        return "Kiste nicht gefunden", 404

    try:
        cur = conn.execute(
            """
            INSERT INTO items (kisten_id, name, einheit, anzahl_soll, anzahl_ist, ablauf_datum, bund)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (kiste["id"], name, einheit, anzahl_soll, anzahl_ist, ablauf_datum, bund),
        )
        item_id = cur.lastrowid
        conn.execute(
            """
            INSERT INTO check_log (kisten_id, item_id, alt_ist, neu_ist, notiz)
            VALUES (?, ?, 0, ?, ?)
            """,
            (kiste["id"], item_id, anzahl_ist, f"Material neu angelegt (Soll: {anzahl_soll} {einheit})"),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return _render_kiste(code, f"'{name}' gibt es in dieser Kiste bereits.")

    conn.close()
    return redirect(url_for("kiste_detail", code=code))


@app.route("/item/<int:item_id>/update", methods=["POST"])
def item_update(item_id: int):
    helfer = (request.form.get("helfer") or "").strip() or None
    delta_raw = request.form.get("delta")

    conn = get_connection()
    item = conn.execute(
        "SELECT id, kisten_id, name, anzahl_ist, ablauf_datum FROM items WHERE id = ?",
        (item_id,),
    ).fetchone()
    if not item:
        conn.close()
        return "Item nicht gefunden", 404

    kiste_code = conn.execute("SELECT code FROM kisten WHERE id = ?", (item["kisten_id"],)).fetchone()["code"]
    alt_ist = item["anzahl_ist"]
    alt_mhd = item["ablauf_datum"]

    if delta_raw is not None:
        neu_ist = max(0, alt_ist + int(delta_raw))
        neu_mhd = alt_mhd
    else:
        neu_ist = max(0, int(request.form.get("anzahl_ist", alt_ist)))
        neu_mhd, mhd_ok = parse_mhd_to_iso(request.form.get("ablauf_datum"))
        if not mhd_ok:
            conn.close()
            return _render_kiste(kiste_code, "Ungültiges MHD-Datum. Bitte TT/MM/JJJJ verwenden (z. B. 01/06/2028).")

    conn.execute(
        "UPDATE items SET anzahl_ist = ?, ablauf_datum = ? WHERE id = ?",
        (neu_ist, neu_mhd, item_id),
    )

    hinweise = []
    if neu_ist != alt_ist:
        hinweise.append(f"Bestand {alt_ist} -> {neu_ist}")
    if neu_mhd != alt_mhd:
        alt_fmt = format_mhd_anzeige(alt_mhd) or "-"
        neu_fmt = format_mhd_anzeige(neu_mhd) or "-"
        hinweise.append(f"MHD {alt_fmt} -> {neu_fmt}")
    notiz = " · ".join(hinweise) if hinweise else "Gespeichert (keine Änderung)"

    conn.execute("""
        INSERT INTO check_log (helfer, kisten_id, item_id, alt_ist, neu_ist, notiz)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (helfer, item["kisten_id"], item_id, alt_ist, neu_ist, notiz))

    conn.commit()
    conn.close()
    return redirect(url_for("kiste_detail", code=kiste_code))


@app.route("/kiste/<code>/check", methods=["POST"])
def check_abschliessen(code: str):
    helfer = (request.form.get("helfer") or "").strip() or "Unbekannt"
    notiz = (request.form.get("notiz") or "").strip() or "Kisten-Check durchgeführt"

    conn = get_connection()
    kiste = conn.execute("SELECT id FROM kisten WHERE code = ?", (code,)).fetchone()
    if not kiste:
        conn.close()
        return "Kiste nicht gefunden", 404

    conn.execute("""
        UPDATE kisten
        SET letzter_check = datetime('now', 'localtime')
        WHERE id = ?
    """, (kiste["id"],))
    conn.execute("""
        INSERT INTO check_log (helfer, kisten_id, notiz)
        VALUES (?, ?, ?)
    """, (helfer, kiste["id"], notiz))
    conn.commit()
    conn.close()
    return redirect(url_for("kiste_detail", code=code))


@app.route("/probleme")
def probleme():
    conn = get_connection()
    rows_raw = conn.execute("""
        SELECT
            i.name, i.einheit, i.anzahl_soll, i.anzahl_ist, i.ablauf_datum,
            k.code AS kiste_code, f.code AS fahrzeug_code
        FROM items i
        JOIN kisten k ON k.id = i.kisten_id
        JOIN fahrzeug f ON f.id = k.fahrzeug_id
        ORDER BY f.code, k.code, i.name
    """).fetchall()
    conn.close()

    rows = []
    for r in rows_raw:
        d = dict(r)
        st = mhd_status(d["ablauf_datum"])
        d["mhd_status"] = st
        d["mhd_anzeige"] = format_mhd_anzeige(d["ablauf_datum"])
        if d["anzahl_ist"] < d["anzahl_soll"] or st in ("expired", "soon"):
            rows.append(d)

    body = render_template_string(PROBLEME_TPL, rows=rows)
    return render_page("Fehlbestände & MHD", body)


@app.route("/log")
def log_view():
    conn = get_connection()
    entries = conn.execute("""
        SELECT
            l.zeitstempel, l.helfer, l.alt_ist, l.neu_ist, l.notiz,
            k.code AS kiste_code, i.name AS item_name
        FROM check_log l
        JOIN kisten k ON k.id = l.kisten_id
        LEFT JOIN items i ON i.id = l.item_id
        ORDER BY l.id DESC
        LIMIT 50
    """).fetchall()
    conn.close()

    body = render_template_string(LOG_TPL, entries=[dict(e) for e in entries])
    return render_page("Protokoll", body)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)