from flask import Flask, request, redirect, session, send_file
import sqlite3
import os
from datetime import datetime
import urllib.parse
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A6

app = Flask(__name__)
app.secret_key = "secret123"

UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

PASSWORD = "1234"

# ================= DATABASE =================

def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

conn = get_db()
conn.execute("""
CREATE TABLE IF NOT EXISTS participants (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT,
    prenom TEXT,
    numero TEXT,
    photo TEXT,
    date_inscription TEXT
)
""")
conn.commit()
conn.close()

# ================= LOGIN =================

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        password = request.form['password']

        if password == PASSWORD:
            session['login'] = True
            return redirect('/')

    return """
    <h2>🔐 Connexion</h2>
    <form method="post">
        <input type="password" name="password" placeholder="Mot de passe">
        <button>Se connecter</button>
    </form>
    """

# ================= LOGOUT =================

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# ================= HOME =================

@app.route('/', methods=['GET', 'POST'])
def home():
    if not session.get('login'):
        return redirect('/login')

    if request.method == 'POST':
        nom = request.form['nom']
        prenom = request.form['prenom']
        numero = request.form['numero']

        date = datetime.now().strftime("%d-%m-%Y")

        photo = request.files['photo']
        filename = ""

        if photo and photo.filename != "":
            filename = photo.filename
            photo.save(os.path.join(UPLOAD_FOLDER, filename))

        conn = get_db()
        conn.execute(
            "INSERT INTO participants (nom, prenom, numero, photo, date_inscription) VALUES (?, ?, ?, ?, ?)",
            (nom, prenom, numero, filename, date)
        )
        conn.commit()

        last_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.close()

        return redirect(f'/ticket/{last_id}')

    return """
    <style>
    body {
        font-family: Arial;
        background: linear-gradient(135deg, #1e3c72, #2a5298);
        display:flex;justify-content:center;align-items:center;height:100vh;
    }
    .box {background:white;padding:30px;border-radius:15px;width:300px;}
    input, button {width:100%;padding:10px;margin:10px 0;}
    button {background:#2a5298;color:white;border:none;}
    </style>

    <div class="box">
        <h2>🎮 VRzone Kinshasa Mall</h2>
        <form method="post" enctype="multipart/form-data">
            <input name="nom" placeholder="Nom" required>
            <input name="prenom" placeholder="Prénom" required>
            <input name="numero" placeholder="WhatsApp" required>
            <input type="file" name="photo">
            <button>S'inscrire</button>
        </form>
        <a href="/participants">📋 Voir participants</a><br>
        <a href="/logout">🚪 Déconnexion</a>
    </div>
    """

# ================= TICKET =================

@app.route('/ticket/<int:id>')
def ticket(id):
    if not session.get('login'):
        return redirect('/login')

    conn = get_db()
    p = conn.execute("SELECT * FROM participants WHERE id=?", (id,)).fetchone()
    conn.close()

    message = (
        "🎮 *TOURNOI PLAYSTATION* 🎮\n\n"
        f"Bonjour {p['prenom']} {p['nom']},\n"
        "Vous êtes inscrit à notre tournoi.\n\n"
        "📍 *VRzone Kinshasa Mall*\n\n"
        f"📅 Date : *06-07-2026*\n"
        "⏰ Heure : *14h*\n\n"
        "✅ Votre ticket est validé"
    )

    encoded_message = urllib.parse.quote(message)

    return f"""
    <style>
    body {{
        margin:0;
        background:#0d2b52;
        display:flex;
        justify-content:center;
        align-items:center;
        height:100vh;
        font-family:Arial;
    }}

    .card {{
        background:white;
        padding:25px;
        border-radius:15px;
        width:300px;
    }}

    .center {{text-align:center;}}

    .btn {{
        display:block;
        margin-top:15px;
        text-align:center;
    }}

    .valide {{
        color:green;
        text-align:center;
        margin-top:10px;
        font-weight:bold;
    }}
    </style>

    <div class="card">
        <div class="center"><b>■ TOURNOI PLAYSTATION</b></div>
        <div class="center">VRzone Kinshasa Mall</div>

        <br>

        Nom : {p['nom']}<br>
        Prénom : {p['prenom']}<br>
        Numéro : {p['numero']}<br><br>

        Date : {p['date_inscription']}<br>
        Heure : 15h

        <div class="valide">✔ TICKET VALIDÉ</div>

        <div class="btn">
            <a href="https://wa.me/{p['numero']}?text={encoded_message}">
            📱 Envoyer WhatsApp
            </a>
        </div>

        <div class="btn">
            <a href="/pdf/{p['id']}">📄 Télécharger PDF</a>
        </div>

        <br>

        <div class="center">
            <a href="/participants">⬅ Retour</a>
        </div>
    </div>
    """

# ================= PDF =================
@app.route('/pdf/<int:id>')
def pdf(id):
    if not session.get('login'):
        return redirect('/login')

    conn = get_db()
    p = conn.execute("SELECT * FROM participants WHERE id=?", (id,)).fetchone()
    conn.close()

    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=(400, 600))

    # 🎯 FOND BLEU (comme ton image)
    c.setFillColorRGB(0.1, 0.25, 0.5)
    c.rect(0, 0, 400, 600, fill=1)

    # 🎯 CARTE BLANCHE CENTRÉE
    c.setFillColorRGB(1, 1, 1)
    c.roundRect(50, 200, 300, 200, 20, fill=1)

    # 🎯 TITRE
    c.setFillColorRGB(0, 0, 0)
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(200, 370, "■ TOURNOI PLAYSTATION")

    c.setFont("Helvetica", 10)
    c.drawCentredString(200, 355, "VRzone Kinshasa Mall")

    # 🎯 INFOS
    c.setFont("Helvetica", 10)
    c.drawString(80, 320, f"Nom : {p['nom']}")
    c.drawString(80, 305, f"Prénom : {p['prenom']}")
    c.drawString(80, 290, f"Numéro : {p['numero']}")

    c.drawString(80, 260, f"Date : {p['date_inscription']}")
    c.drawString(80, 245, "Heure : 15h")

    # 🎯 VALIDÉ
    c.setFillColorRGB(0, 0.6, 0)
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(200, 220, "✔ TICKET VALIDÉ")

    c.save()
    buffer.seek(0)

    return send_file(buffer,
        as_attachment=True,
        download_name="ticket_vrzone.pdf",
        mimetype='application/pdf')
# ================= PARTICIPANTS =================

@app.route('/participants')
def participants():
    if not session.get('login'):
        return redirect('/login')

    search = request.args.get("search", "")

    conn = get_db()

    if search:
        data = conn.execute(
            "SELECT * FROM participants WHERE nom LIKE ? OR prenom LIKE ?",
            ('%' + search + '%', '%' + search + '%')
        ).fetchall()
    else:
        data = conn.execute("SELECT * FROM participants").fetchall()

    conn.close()

    html = """
    <h2>📋 Participants</h2>

    <form>
        <input name="search" placeholder="Rechercher...">
        <button>🔍</button>
    </form>

    <table border="1" cellpadding="10">
    <tr>
        <th>Photo</th>
        <th>Nom</th>
        <th>Prénom</th>
        <th>Numéro</th>
        <th>Date</th>
        <th>Action</th>
    </tr>
    """

    for p in data:
        photo = p['photo'] if p['photo'] else "default.png"

        html += f"""
        <tr>
            <td><img src="/static/uploads/{photo}" width="50"></td>
            <td>{p['nom']}</td>
            <td>{p['prenom']}</td>
            <td>{p['numero']}</td>
            <td>{p['date_inscription']}</td>
            <td>
                <a href="/edit/{p['id']}">✏️</a>
                <a href="/delete/{p['id']}">❌</a>
            </td>
        </tr>
        """

    html += "</table><br><a href='/'>⬅ Retour</a>"

    return html

# ================= DELETE =================

@app.route('/delete/<int:id>')
def delete(id):
    if not session.get('login'):
        return redirect('/login')

    conn = get_db()
    conn.execute("DELETE FROM participants WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect('/participants')

# ================= EDIT =================

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit(id):
    if not session.get('login'):
        return redirect('/login')

    conn = get_db()

    if request.method == 'POST':
        nom = request.form['nom']
        prenom = request.form['prenom']
        numero = request.form['numero']

        photo = request.files['photo']
        filename = request.form['old_photo']

        if photo and photo.filename != "":
            filename = photo.filename
            photo.save("static/uploads/" + filename)

        conn.execute("""
            UPDATE participants
            SET nom=?, prenom=?, numero=?, photo=?
            WHERE id=?
        """, (nom, prenom, numero, filename, id))

        conn.commit()
        conn.close()

        return redirect('/participants')

    participant = conn.execute(
        "SELECT * FROM participants WHERE id=?",
        (id,)
    ).fetchone()

    conn.close()

    return f"""
    <h2>✏️ Modifier</h2>

    <form method="post" enctype="multipart/form-data">
        <input name="nom" value="{participant['nom']}"><br><br>
        <input name="prenom" value="{participant['prenom']}"><br><br>
        <input name="numero" value="{participant['numero']}"><br><br>

        <img src="/static/uploads/{participant['photo']}" width="100"><br><br>

        <input type="file" name="photo"><br><br>

        <input type="hidden" name="old_photo" value="{participant['photo']}">

        <button>💾 Enregistrer</button>
    </form>

    <br><a href="/participants">⬅ Retour</a>
    """

# ================= RUN =================

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=10000)