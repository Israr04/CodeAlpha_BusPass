import os, hmac, hashlib, secrets, sqlite3
from flask import Flask, request, jsonify, abort

app = Flask(__name__)
DB = "bus.db"
SECRET = os.environ.get("TICKET_SECRET", "dev-only-change-me").encode()

# Prices and capacity live on the SERVER only, never trusted from the browser
ROUTES = {
    "R1": {"name": "Tambaram - Broadway", "price": 15, "seats": 40},
    "R2": {"name": "Guindy - Velachery",  "price": 20, "seats": 40},
    "R3": {"name": "Koyambedu - Airport", "price": 40, "seats": 30},
}

def init_db():
    con = sqlite3.connect(DB)
    con.executescript("""
    CREATE TABLE IF NOT EXISTS trips(route_id TEXT PRIMARY KEY, seats_left INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS tickets(code TEXT PRIMARY KEY, route_id TEXT, passenger TEXT,
                                       price INTEGER, sig TEXT);
    """)
    for rid, r in ROUTES.items():
        con.execute("INSERT OR IGNORE INTO trips VALUES (?,?)", (rid, r["seats"]))
    con.commit()
    con.close()

def sign(code, rid, price):
    """HMAC signature: any change to the ticket (code, route or price) breaks it."""
    return hmac.new(SECRET, f"{code}|{rid}|{price}".encode(), hashlib.sha256).hexdigest()[:16]

@app.get("/")
def home():
    return "Cloud Bus Pass API. See /routes, POST /book, GET /verify/<ticket>"

@app.get("/routes")
def routes():
    con = sqlite3.connect(DB)
    seats = dict(con.execute("SELECT route_id, seats_left FROM trips").fetchall())
    con.close()
    return jsonify([{"id": k, "name": v["name"], "price": v["price"], "seats_left": seats[k]}
                    for k, v in ROUTES.items()])

@app.post("/book")
def book():
    d = request.get_json(silent=True) or {}
    rid, name = d.get("route_id"), str(d.get("passenger") or "").strip()[:60]
    if rid not in ROUTES or not name:
        abort(400)
    con = sqlite3.connect(DB, isolation_level=None)   # manual transaction control
    try:
        con.execute("BEGIN IMMEDIATE")                # locks the DB: no double-booking
        seats = con.execute("SELECT seats_left FROM trips WHERE route_id=?", (rid,)).fetchone()[0]
        if seats <= 0:
            con.execute("ROLLBACK")
            return {"error": "sold out"}, 409
        con.execute("UPDATE trips SET seats_left = seats_left - 1 WHERE route_id=?", (rid,))
        price = ROUTES[rid]["price"]
        code = secrets.token_hex(8)
        sig = sign(code, rid, price)
        con.execute("INSERT INTO tickets VALUES (?,?,?,?,?)", (code, rid, name, price, sig))
        con.execute("COMMIT")
    finally:
        con.close()
    return {"ticket": f"{code}-{sig}", "price": price}, 201

@app.get("/verify/<ticket>")
def verify(ticket):
    try:
        code, sig = ticket.rsplit("-", 1)
    except ValueError:
        return {"valid": False}, 400
    con = sqlite3.connect(DB)
    row = con.execute("SELECT route_id, passenger, price FROM tickets WHERE code=?", (code,)).fetchone()
    con.close()
    if not row or not hmac.compare_digest(sign(code, row[0], row[2]), sig):
        return {"valid": False}, 404
    return {"valid": True, "route": ROUTES[row[0]]["name"], "passenger": row[1], "price": row[2]}

init_db()

if __name__ == "__main__":
    app.run(debug=True)
