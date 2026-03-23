
from flask import Flask, request, jsonify, render_template, redirect, session
import sqlite3, hashlib, random, string, datetime

app = Flask(__name__)
app.secret_key = "troque_essa_senha"
DB = "saas.db"

def connect():
    return sqlite3.connect(DB)

def init_db():
    conn = connect()
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS keys(
        id INTEGER PRIMARY KEY,
        key_hash TEXT UNIQUE,
        status TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS logs(
        id INTEGER PRIMARY KEY,
        action TEXT,
        date TEXT
    )""")

    conn.commit()
    conn.close()

def log(msg):
    conn = connect()
    c = conn.cursor()
    c.execute("INSERT INTO logs (action, date) VALUES (?, ?)", (msg, str(datetime.datetime.now())))
    conn.commit()
    conn.close()

def hash_key(k):
    return hashlib.sha256(k.encode()).hexdigest()

def gerar_key():
    conn = connect()
    c = conn.cursor()

    while True:
        k = ''.join(random.choices(string.ascii_letters+string.digits, k=40))
        h = hash_key(k)

        c.execute("SELECT * FROM keys WHERE key_hash=?", (h,))
        if not c.fetchone():
            c.execute("INSERT INTO keys (key_hash, status) VALUES (?, ?)", (h, "ativa"))
            conn.commit()
            conn.close()
            log("KEY GERADA")
            return k

@app.route("/api/login", methods=["POST"])
def api_login():
    k = request.json.get("key")
    h = hash_key(k)

    conn = connect()
    c = conn.cursor()
    c.execute("SELECT status FROM keys WHERE key_hash=?", (h,))
    res = c.fetchone()
    conn.close()

    if not res:
        return jsonify({"status":"erro"})
    if res[0] == "banida":
        return jsonify({"status":"banida"})

    log("LOGIN OK")
    return jsonify({"status":"ok"})

@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        if request.form["user"] == "admin" and request.form["pass"] == "admin123":
            session["admin"] = True
            return redirect("/dashboard")
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if not session.get("admin"):
        return redirect("/")

    conn = connect()
    c = conn.cursor()

    keys = c.execute("SELECT key_hash, status FROM keys").fetchall()
    logs = c.execute("SELECT action, date FROM logs ORDER BY id DESC LIMIT 10").fetchall()

    conn.close()

    return render_template("dashboard.html", keys=keys, logs=logs)

@app.route("/gerar")
def gerar():
    if not session.get("admin"):
        return redirect("/")
    gerar_key()
    return redirect("/dashboard")

@app.route("/banir/<key>")
def banir(key):
    conn = connect()
    c = conn.cursor()
    c.execute("UPDATE keys SET status='banida' WHERE key_hash=?", (key,))
    conn.commit()
    conn.close()
    log("BANIDO")
    return redirect("/dashboard")

init_db()

if __name__ == "__main__":
    app.run()
