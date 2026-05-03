"""
NBA Player Comparison - Flask Backend
CSE 412 - Phase 03 - Group 26
"""

import os
from functools import wraps

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(_BASE_DIR, ".env"))

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or "dev-secret-change-in-production"
# ---------------------------------------------------------------------------
# DATABASE (Neon PostgreSQL)
# Set DATABASE_URL in a .env file (see .env.example) or in the environment.
# Neon: Dashboard → your project → Connection string → copy "psql" / URI.
# ---------------------------------------------------------------------------
DATABASE_URL = os.environ.get("DATABASE_URL", "")

# Staff-only mutations: set ADMIN_PASSWORD in .env (shared team password).
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")


def get_db():
    """Get a database connection."""
    if not DATABASE_URL:
        raise RuntimeError(
            "DATABASE_URL is not set. Add it to a .env file (DATABASE_URL=...) "
            "or set the environment variable to your Neon connection string."
        )
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    return conn


def require_admin(view):
    """Require a valid staff login session (see /api/admin/login)."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return jsonify({"error": "Admin session required"}), 403
        return view(*args, **kwargs)

    return wrapped


# ---- PAGES ----------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


# ---- ADMIN (session) ------------------------------------------------------

@app.route("/api/admin/status", methods=["GET"])
def admin_status():
    return jsonify({"admin": bool(session.get("admin"))})


@app.route("/api/admin/login", methods=["POST"])
def admin_login():
    if not ADMIN_PASSWORD:
        return jsonify(
            {
                "error": "ADMIN_PASSWORD is not configured on the server. "
                "Set ADMIN_PASSWORD in your .env file."
            }
        ), 503

    data = request.get_json(silent=True) or {}
    if data.get("password") == ADMIN_PASSWORD:
        session["admin"] = True
        session.permanent = True
        return jsonify({"ok": True, "admin": True})
    return jsonify({"error": "Invalid password"}), 401


@app.route("/api/admin/logout", methods=["POST"])
def admin_logout():
    session.pop("admin", None)
    return jsonify({"ok": True, "admin": False})


# ---- READ ENDPOINTS -------------------------------------------------------

@app.route("/api/players", methods=["GET"])
def get_players():
    """Get all players with their team info. Optional ?search= filter."""
    search = request.args.get("search", "").strip()
    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    if search:
        cur.execute("""
            SELECT p.playerid, p.teamid, p.firstname, p.lastname,
                   p.birthdate, p.weight, p.height, p.age, p.college,
                   t.name AS teamname, t.abbreviation
            FROM player p
            LEFT JOIN team t ON p.teamid = t.teamid
            WHERE LOWER(p.firstname) LIKE LOWER(%s)
               OR LOWER(p.lastname) LIKE LOWER(%s)
               OR LOWER(CONCAT(p.firstname, ' ', p.lastname)) LIKE LOWER(%s)
            ORDER BY p.lastname, p.firstname
            LIMIT 100
        """, (f"%{search}%", f"%{search}%", f"%{search}%"))
    else:
        cur.execute("""
            SELECT p.playerid, p.teamid, p.firstname, p.lastname,
                   p.birthdate, p.weight, p.height, p.age, p.college,
                   t.name AS teamname, t.abbreviation
            FROM player p
            LEFT JOIN team t ON p.teamid = t.teamid
            ORDER BY p.lastname, p.firstname
            LIMIT 100
        """)

    players = cur.fetchall()
    cur.close()
    conn.close()

    # Convert date objects to strings
    for p in players:
        if p["birthdate"]:
            p["birthdate"] = str(p["birthdate"])

    return jsonify(players)


@app.route("/api/players/<int:player_id>", methods=["GET"])
def get_player(player_id):
    """Get a single player with their stats and team."""
    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    cur.execute("""
        SELECT p.playerid, p.teamid, p.firstname, p.lastname,
               p.birthdate, p.weight, p.height, p.age, p.college,
               t.name AS teamname, t.abbreviation, t.city,
               cs.statid, cs.ppg, cs.rpg, cs.apg,
               cs.stealspg, cs.blockspg, cs.topg,
               cs.fg_pct, cs.threep_pct
        FROM player p
        LEFT JOIN team t ON p.teamid = t.teamid
        LEFT JOIN career_stats cs ON p.playerid = cs.playerid
        WHERE p.playerid = %s
    """, (player_id,))

    player = cur.fetchone()
    cur.close()
    conn.close()

    if not player:
        return jsonify({"error": "Player not found"}), 404

    if player["birthdate"]:
        player["birthdate"] = str(player["birthdate"])

    return jsonify(player)


@app.route("/api/compare", methods=["GET"])
def compare_players():
    """Compare two players side-by-side. ?p1=ID&p2=ID"""
    p1_id = request.args.get("p1", type=int)
    p2_id = request.args.get("p2", type=int)

    if not p1_id or not p2_id:
        return jsonify({"error": "Provide both p1 and p2 player IDs"}), 400

    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    cur.execute("""
        SELECT p.playerid, p.firstname, p.lastname,
               p.height, p.weight, p.college,
               t.name AS teamname, t.abbreviation,
               cs.ppg, cs.rpg, cs.apg,
               cs.stealspg, cs.blockspg, cs.topg,
               cs.fg_pct, cs.threep_pct
        FROM player p
        LEFT JOIN team t ON p.teamid = t.teamid
        LEFT JOIN career_stats cs ON p.playerid = cs.playerid
        WHERE p.playerid IN (%s, %s)
    """, (p1_id, p2_id))

    results = cur.fetchall()
    cur.close()
    conn.close()

    return jsonify(results)


@app.route("/api/teams", methods=["GET"])
def get_teams():
    """Get all teams."""
    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT * FROM team ORDER BY name")
    teams = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify(teams)


# ---- CREATE ENDPOINTS -----------------------------------------------------

@app.route("/api/players", methods=["POST"])
@require_admin
def create_player():
    """Insert a new player (staff only)."""
    data = request.json
    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    try:
        cur.execute("""
            INSERT INTO player (playerid, teamid, firstname, lastname,
                                birthdate, weight, height, age, college)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING *
        """, (
            data.get("playerid"),
            data.get("teamid") or None,
            data["firstname"],
            data["lastname"],
            data.get("birthdate") or None,
            data.get("weight") or None,
            data.get("height") or None,
            data.get("age") or None,
            data.get("college") or None,
        ))
        player = cur.fetchone()

        # Also create a career_stats record if stats provided
        if any(data.get(k) for k in ["ppg", "rpg", "apg"]):
            cur.execute("""
                INSERT INTO career_stats (playerid, ppg, rpg, apg,
                    stealspg, blockspg, topg, fg_pct, threep_pct)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                player["playerid"],
                data.get("ppg") or 0,
                data.get("rpg") or 0,
                data.get("apg") or 0,
                data.get("stealspg") or 0,
                data.get("blockspg") or 0,
                data.get("topg") or 0,
                data.get("fg_pct") or 0,
                data.get("threep_pct") or 0,
            ))

        if player["birthdate"]:
            player["birthdate"] = str(player["birthdate"])

        return jsonify(player), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        cur.close()
        conn.close()


@app.route("/api/teams", methods=["POST"])
@require_admin
def create_team():
    """Insert a new team (staff only)."""
    data = request.json
    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    try:
        cur.execute("""
            INSERT INTO team (teamid, name, city, abbreviation)
            VALUES (%s, %s, %s, %s)
            RETURNING *
        """, (
            data["teamid"],
            data["name"],
            data["city"],
            data["abbreviation"],
        ))
        team = cur.fetchone()
        return jsonify(team), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        cur.close()
        conn.close()


@app.route("/api/players/<int:player_id>", methods=["PUT"])
@require_admin
def update_player(player_id):
    """Update player profile fields only (staff only). Career stats stay in the DB or add flow."""
    data = request.get_json(silent=True) or {}
    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    try:
        tid = data.get("teamid")
        if tid in ("", None):
            tid = None
        else:
            tid = int(tid)

        def _int_or_none(val):
            if val is None or val == "":
                return None
            return int(val)

        fn = (data.get("firstname") or "").strip()
        ln = (data.get("lastname") or "").strip()
        if not fn or not ln:
            return jsonify({"error": "First and last name are required"}), 400

        cur.execute(
            """
            UPDATE player
            SET firstname = %s,
                lastname  = %s,
                teamid    = %s,
                birthdate = %s,
                weight    = %s,
                height    = %s,
                age       = %s,
                college   = %s
            WHERE playerid = %s
            RETURNING *
            """,
            (
                fn,
                ln,
                tid,
                data.get("birthdate") or None,
                _int_or_none(data.get("weight")),
                data.get("height") or None,
                _int_or_none(data.get("age")),
                data.get("college") or None,
                player_id,
            ),
        )
        player = cur.fetchone()

        if not player:
            return jsonify({"error": "Player not found"}), 404

        if player["birthdate"]:
            player["birthdate"] = str(player["birthdate"])

        return jsonify(player)

    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        cur.close()
        conn.close()


@app.route("/api/teams/<int:team_id>", methods=["DELETE"])
@require_admin
def delete_team(team_id):
    """Delete a team (staff only)."""
    conn = get_db()
    cur = conn.cursor()

    try:
        cur.execute(
            "DELETE FROM team WHERE teamid = %s RETURNING teamid", (team_id,))
        deleted = cur.fetchone()

        if not deleted:
            return jsonify({"error": "Team not found"}), 404

        return jsonify({"message": "Team deleted", "teamid": team_id})

    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        cur.close()
        conn.close()


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True, port=5000)
