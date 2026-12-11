import os
import random
from flask import (
    Blueprint, abort, current_app, jsonify, render_template,
    request, send_from_directory, session
)
from ..database import get_db

public_bp = Blueprint("public", __name__)

GENRES_LIST = [
    "Action", "Aventure", "Romance", "Comédie",
    "Horreur", "Fantastique", "Drame", "Science-fiction"
]

@public_bp.route("/api/captcha/challenge", methods=["GET"])
def captcha_challenge():
    a = random.randint(2, 9)
    b = random.randint(1, 9)
    session["captcha_answer"] = str(a + b)
    return jsonify({"question": f"{a} + {b}"})

@public_bp.route("/api/captcha/verify", methods=["POST"])
def captcha_verify():
    data = request.get_json(silent=True) or {}
    answer = str(data.get("answer", "")).strip()
    expected = session.get("captcha_answer")
    if expected and answer == expected:
        session["human_verified"] = True
        session.pop("captcha_answer", None)
        return jsonify({"verified": True})
    return jsonify({"verified": False, "error": "Réponse incorrecte."}), 400

@public_bp.route("/media/<path:filename>")
def serve_media(filename):
    media_root = current_app.config["ANIME_MEDIA_ROOT"]
    full_path = os.path.abspath(os.path.join(media_root, filename))
    if not full_path.startswith(os.path.abspath(media_root)):
        abort(403)
    if not os.path.exists(full_path):
        abort(404)
    return send_from_directory(media_root, filename)

@public_bp.route("/")
def index():
    db = get_db()
    featured = db.execute("SELECT * FROM animes WHERE is_featured = 1 ORDER BY id DESC LIMIT 1").fetchone()
    if not featured:
        featured = db.execute("SELECT * FROM animes ORDER BY id DESC LIMIT 1").fetchone()

    popular = db.execute("""
        SELECT a.*, COUNT(e.id) as ep_count
        FROM animes a LEFT JOIN episodes e ON a.id = e.anime_id
        GROUP BY a.id ORDER BY a.views DESC LIMIT 12
    """).fetchall()

    latest_animes = db.execute("""
        SELECT a.*, COUNT(e.id) as ep_count
        FROM animes a LEFT JOIN episodes e ON a.id = e.anime_id
        GROUP BY a.id ORDER BY a.created_at DESC LIMIT 12
    """).fetchall()

    latest_episodes = db.execute("""
        SELECT e.*, a.title as anime_title, a.poster_path, a.id as anime_id
        FROM episodes e JOIN animes a ON e.anime_id = a.id
        ORDER BY e.created_at DESC LIMIT 10
    """).fetchall()

    ranking = db.execute("""
        SELECT a.*, COUNT(e.id) as ep_count
        FROM animes a LEFT JOIN episodes e ON a.id = e.anime_id
        GROUP BY a.id ORDER BY a.views DESC, a.year DESC LIMIT 10
    """).fetchall()

    return render_template(
        "index.html",
        featured=featured,
        popular=popular,
        latest_animes=latest_animes,
        latest_episodes=latest_episodes,
        ranking=ranking,
        genres=GENRES_LIST,
        human_verified=session.get("human_verified", False)
    )

@public_bp.route("/api/search")
def api_search():
    q = request.args.get("q", "").strip()
    genre = request.args.get("genre", "").strip()
    page = max(1, int(request.args.get("page", 1)))
    per_page = 24
    offset = (page - 1) * per_page

    db = get_db()
    conditions = []
    params = []

    if q:
        conditions.append("(a.title LIKE ? OR a.genres LIKE ? OR CAST(a.year AS TEXT) LIKE ? OR a.status LIKE ?)")
        like_q = f"%{q}%"
        params.extend([like_q, like_q, like_q, like_q])

    if genre:
        conditions.append("a.genres LIKE ?")
        params.append(f"%{genre}%")

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    query = f"""
        SELECT a.*, COUNT(e.id) as ep_count
        FROM animes a LEFT JOIN episodes e ON a.id = e.anime_id
        {where_clause}
        GROUP BY a.id
        ORDER BY a.created_at DESC
        LIMIT ? OFFSET ?
    """
    params.extend([per_page, offset])
    rows = db.execute(query, params).fetchall()

    results = [dict(row) for row in rows]
    return jsonify({"results": results, "page": page})

@public_bp.route("/anime/<int:anime_id>")
def anime_detail(anime_id):
    db = get_db()
    anime = db.execute("SELECT * FROM animes WHERE id = ?", (anime_id,)).fetchone()
    if not anime:
        abort(404)

    db.execute("UPDATE animes SET views = views + 1 WHERE id = ?", (anime_id,))
    db.commit()

    episodes = db.execute("""
        SELECT * FROM episodes
        WHERE anime_id = ?
        ORDER BY season_number ASC, episode_number ASC
    """, (anime_id,)).fetchall()

    ep_id = request.args.get("ep", type=int)
    current_ep = None
    if episodes:
        if ep_id:
            current_ep = next((e for e in episodes if e["id"] == ep_id), episodes[0])
        else:
            current_ep = episodes[0]

    return render_template(
        "anime_detail.html",
        anime=anime,
        episodes=episodes,
        current_ep=current_ep,
        human_verified=session.get("human_verified", False)
    )