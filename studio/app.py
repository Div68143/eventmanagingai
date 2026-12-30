"""Local multi-user app. Start with python app.py."""

import os, secrets, sqlite3, re, time, io, csv
from datetime import datetime
from pathlib import Path
from flask import (
    Flask,
    g,
    session,
    request,
    render_template,
    abort,
    redirect,
    flash,
    Response,
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
root = Path(__file__).parent
key = root / ".session-key"
if not key.exists():
    key.write_text(secrets.token_hex(32))
app.config.update(
    SECRET_KEY=key.read_text(),
    SESSION_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=65000,
    DATABASE=root / "local.sqlite3",
)


def db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"], timeout=8)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


@app.teardown_appcontext
def close(error):
    if "db" in g:
        g.db.close()


def init():
    with app.app_context():
        db().executescript(
            "CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT UNIQUE COLLATE NOCASE,password TEXT,staff INTEGER);"
            + SCHEMA
        )


def query(sql, *args):
    return db().execute(sql, args)


def one(sql, *args):
    return query(sql, *args).fetchone()


def field(name, limit=100):
    value = request.form.get(name, "").strip()
    if not 0 < len(value) <= limit:
        abort(400)
    return value


def back(message, url="/"):
    flash(message)
    return redirect(url)


@app.before_request
def protect():
    if request.endpoint == "static":
        return
    g.token = session.setdefault("csrf", secrets.token_urlsafe())
    if request.method == "POST" and not secrets.compare_digest(
        request.form.get("csrf", "").encode(), g.token.encode()
    ):
        abort(403)
    g.user = one("SELECT id,name,staff FROM users WHERE id=?", session.get("id"))
    if not g.user and request.endpoint not in ("auth", "join"):
        return redirect("/login")


@app.route("/login", methods=["GET", "POST"])
def auth():
    if request.method == "GET":
        return render_template("login.html", title=TITLE)
    name = field("name", 32)
    password = request.form.get("password", "")
    if not re.fullmatch("[A-Za-z0-9._-]{3,32}", name):
        return back(
            "Use 3–32 letters, numbers, dots, underscores or hyphens.", "/login"
        )
    if request.form.get("mode") == "register":
        if not 8 <= len(password) <= 128:
            return back("Choose a password of 8–128 characters.", "/login")
        digest = generate_password_hash(password)
        try:
            with db():
                query(
                    "INSERT INTO users(name,password,staff) SELECT ?,?,NOT EXISTS(SELECT 1 FROM users)",
                    name,
                    digest,
                )
        except sqlite3.IntegrityError:
            return back("Username already in use.", "/login")
    user = one("SELECT * FROM users WHERE name=?", name)
    if not user or not check_password_hash(user["password"], password):
        return back("Check your username and password.", "/login")
    dest = session.get("dest", "/")
    session.clear()
    session["id"] = user["id"]
    return redirect(dest)


@app.post("/logout")
def logout():
    session.clear()
    return redirect("/login")


def export(rows):
    out = io.StringIO()
    writer = csv.writer(out)
    for row in rows:
        writer.writerow(
            [
                (
                    "'" + v
                    if isinstance(v, str) and v.startswith(("=", "+", "-", "@"))
                    else v
                )
                for v in row
            ]
        )
    return Response(
        out.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": 'attachment; filename="report.csv"'},
    )


TITLE = "Gather"
SCHEMA = """
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,owner INTEGER REFERENCES users,title TEXT,venue TEXT,starts TEXT,capacity INTEGER,details TEXT);
CREATE TABLE IF NOT EXISTS guests(event INTEGER REFERENCES events ON DELETE CASCADE,person INTEGER REFERENCES users,PRIMARY KEY(event,person));
"""


def owner(i):
    if not one("SELECT id FROM events WHERE id=? AND owner=?", i, g.user["id"]):
        abort(403)


@app.get("/")
def home():
    from recommend import recommend

    events = query(
        """SELECT e.*,u.name,(SELECT count(*) FROM guests WHERE event=e.id) AS total,
        EXISTS(SELECT 1 FROM guests WHERE event=e.id AND person=?) AS joined
        FROM events e JOIN users u ON u.id=e.owner ORDER BY starts""",
        g.user["id"],
    ).fetchall()
    interests = request.args.get("interests", "")[:200]
    if interests.strip():
        events = recommend(
            [e for e in events if e["starts"] > datetime.now().isoformat()], interests
        )
    edit = None
    if request.args.get("edit"):
        owner(request.args["edit"])
        edit = one("SELECT * FROM events WHERE id=?", request.args["edit"])
    return render_template(
        "home.html",
        title=TITLE,
        events=events,
        interests=interests,
        edit=edit,
        now=datetime.now().isoformat(),
    )


@app.post("/save")
def save():
    i = request.form.get("id")
    starts = field("starts")
    try:
        capacity = int(field("capacity"))
        if (
            not 1 <= capacity <= 50000
            or datetime.fromisoformat(starts) <= datetime.now()
        ):
            raise ValueError
    except (ValueError, TypeError):
        return back("Choose a future time and capacity between 1 and 50,000.")
    fields = (field("title"), field("venue"), starts, capacity, field("details", 2000))
    with db():
        query("BEGIN IMMEDIATE")
        if i:
            owner(i)
            if one("SELECT count(*) FROM guests WHERE event=?", i)[0] > capacity:
                return back("Capacity is below current registrations.")
            query(
                "UPDATE events SET title=?,venue=?,starts=?,capacity=?,details=? WHERE id=?",
                *fields,
                i
            )
        else:
            query(
                "INSERT INTO events(title,venue,starts,capacity,details,owner) VALUES(?,?,?,?,?,?)",
                *fields,
                g.user["id"]
            )
    return back("Event saved.")


@app.post("/<int:i>/<action>")
def change(i, action):
    uid = g.user["id"]
    with db():
        query("BEGIN IMMEDIATE")
        e = one("SELECT * FROM events WHERE id=?", i)
        if not e:
            abort(404)
        if action == "remove":
            owner(i)
            query("DELETE FROM events WHERE id=?", i)
        elif action == "join":
            if e["starts"] <= datetime.now().isoformat():
                return back("Registration closed.")
            if one("SELECT count(*) FROM guests WHERE event=?", i)[0] >= e["capacity"]:
                return back("Event full.")
            query("INSERT OR IGNORE INTO guests VALUES(?,?)", i, uid)
        elif action == "leave":
            query("DELETE FROM guests WHERE event=? AND person=?", i, uid)
        else:
            abort(404)
    return back("Updated.")


@app.get("/<int:i>/roster")
def roster(i):
    owner(i)
    return export(
        [
            ["Username"],
            *query(
                "SELECT name FROM guests JOIN users ON person=users.id WHERE event=? ORDER BY name",
                i,
            ),
        ]
    )


if __name__ == "__main__":
    init()
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=5011)
