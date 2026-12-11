import os
import shutil
import time
from datetime import date
from flask import (
    Blueprint, abort, current_app, flash, jsonify,
    redirect, render_template, request, session, url_for
)
from werkzeug.security import check_password_hash
from ..database import get_db
from ..utils import (
    admin_required, get_anime_folder, get_storage_stats,
    save_image, save_video
)

admin_bp = Blueprint("admin", __name__)

# Protection anti-bruteforce en mémoire par IP
LOGIN_ATTEMPTS = {}
MAX_ATTEMPTS = 5
LOCKOUT_SECONDS = 300

GENRES_LIST = [
    "Action", "Aventure", "Romance", "Comédie",
    "Horreur", "Fantastique", "Drame", "Science-fiction"
]

@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    ip = request.remote_addr or "unknown"
    record = LOGIN_ATTEMPTS.get(ip, {"count": 0, "locked_until": 0})

    if time.time() < record["locked_until"]:
        remaining = int(record["locked_until"] - time.time())
        flash(f"Trop de tentatives. Réessayez dans {remaining} secondes.", "error")
        return render_template("admin/login.html"), 429

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        valid_user = os.environ.get("ADMIN_USERNAME") or current_app.config.get("ADMIN_USERNAME", "")

        plain_pw = os.environ.get("ADMIN_PASSWORD") or current_app.config.get("ADMIN_PASSWORD", "")

        valid_hash = os.environ.get("ADMIN_PASSWORD_HASH") or current_app.config.get("ADMIN_PASSWORD_HASH", "")

        pw_ok = (password == plain_pw) if plain_pw else (bool(valid_hash) and check_password_hash(valid_hash, password))

        if username == valid_user and pw_ok:
            LOGIN_ATTEMPTS.pop(ip, None)
            session.clear()
            session["is_admin_authenticated"] = True
            session["human_verified"] = True
            return redirect(url_for("admin.dashboard"))
        else:
            record["count"] += 1
            if record["count"] >= MAX_ATTEMPTS:
                record["locked_until"] = time.time() + LOCKOUT_SECONDS
                record["count"] = 0
            LOGIN_ATTEMPTS[ip] = record
            flash("Identifiants administrateur invalides.", "error")

    return render_template("admin/login.html")

@admin_bp.route("/logout")
def logout():
    session.pop("is_admin_authenticated", None)
    return redirect(url_for("admin.login"))

@admin_bp.route("/")
@admin_required
def dashboard():
    db = get_db()
    total_animes = db.execute("SELECT COUNT(*) FROM animes").fetchone()[0]
    total_episodes = db.execute("SELECT COUNT(*) FROM episodes").fetchone()[0]
    file_count, storage_mb = get_storage_stats(current_app.config["ANIME_MEDIA_ROOT"])

    animes = db.execute("""
        SELECT a.*, COUNT(e.id) as ep_count
        FROM animes a LEFT JOIN episodes e ON a.id = e.anime_id
        GROUP BY a.id ORDER BY a.created_at DESC
    """).fetchall()

    return render_template(
        "admin/dashboard.html",
        total_animes=total_animes,
        total_episodes=total_episodes,
        file_count=file_count,
        storage_mb=storage_mb,
        animes=animes
    )

@admin_bp.route("/anime/new", methods=["GET", "POST"])
@admin_required
def add_anime():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        release_date = request.form.get("release_date", "").strip()
        year = request.form.get("year", type=int)
        genres = ", ".join(request.form.getlist("genres"))
        status = request.form.get("status", "En cours")
        seasons_count = request.form.get("seasons_count", type=int) or 1
        is_featured = 1 if request.form.get("is_featured") else 0

        if not title or not year:
            flash("Le titre et l'année sont obligatoires.", "error")
            return render_template("admin/anime_form.html", anime=None, genres_list=GENRES_LIST)

        db = get_db()
        if is_featured:
            db.execute("UPDATE animes SET is_featured = 0")

        cursor = db.execute("""
            INSERT INTO animes (folder_slug, title, description, release_date, year, genres, status, seasons_count, is_featured)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, ("temp", title, description, release_date, year, genres, status, seasons_count, is_featured))
        anime_id = cursor.lastrowid

        slug, folder_path = get_anime_folder(anime_id)

        try:
            poster_file = save_image(request.files.get("poster"), folder_path, "poster")
            banner_file = save_image(request.files.get("banner"), folder_path, "banner")
        except ValueError as e:
            db.rollback()
            flash(str(e), "error")
            return render_template("admin/anime_form.html", anime=None, genres_list=GENRES_LIST)

        poster_rel = f"{slug}/{poster_file}" if poster_file else None
        banner_rel = f"{slug}/{banner_file}" if banner_file else None

        db.execute("""
            UPDATE animes SET folder_slug = ?, poster_path = ?, banner_path = ? WHERE id = ?
        """, (slug, poster_rel, banner_rel, anime_id))
        db.commit()

        flash("Anime créé avec succès.", "success")
        return redirect(url_for("admin.dashboard"))

    return render_template("admin/anime_form.html", anime=None, genres_list=GENRES_LIST)

@admin_bp.route("/anime/<int:anime_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_anime(anime_id):
    db = get_db()
    anime = db.execute("SELECT * FROM animes WHERE id = ?", (anime_id,)).fetchone()
    if not anime:
        abort(404)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        release_date = request.form.get("release_date", "").strip()
        year = request.form.get("year", type=int)
        genres = ", ".join(request.form.getlist("genres"))
        status = request.form.get("status", "En cours")
        seasons_count = request.form.get("seasons_count", type=int) or 1
        is_featured = 1 if request.form.get("is_featured") else 0

        if is_featured:
            db.execute("UPDATE animes SET is_featured = 0")

        slug, folder_path = get_anime_folder(anime_id)
        poster_rel = anime["poster_path"]
        banner_rel = anime["banner_path"]

        try:
            new_poster = save_image(request.files.get("poster"), folder_path, "poster")
            if new_poster:
                poster_rel = f"{slug}/{new_poster}"

            new_banner = save_image(request.files.get("banner"), folder_path, "banner")
            if new_banner:
                banner_rel = f"{slug}/{new_banner}"
        except ValueError as e:
            flash(str(e), "error")
            return render_template("admin/anime_form.html", anime=anime, genres_list=GENRES_LIST)

        db.execute("""
            UPDATE animes
            SET title = ?, description = ?, release_date = ?, year = ?, genres = ?,
                status = ?, seasons_count = ?, poster_path = ?, banner_path = ?, is_featured = ?
            WHERE id = ?
        """, (title, description, release_date, year, genres, status, seasons_count, poster_rel, banner_rel, is_featured, anime_id))
        db.commit()

        flash("Anime mis à jour.", "success")
        return redirect(url_for("admin.dashboard"))

    return render_template("admin/anime_form.html", anime=anime, genres_list=GENRES_LIST)

@admin_bp.route("/anime/<int:anime_id>/delete", methods=["POST"])
@admin_required
def delete_anime(anime_id):
    db = get_db()
    anime = db.execute("SELECT * FROM animes WHERE id = ?", (anime_id,)).fetchone()
    if anime:
        folder_path = os.path.join(current_app.config["ANIME_MEDIA_ROOT"], anime["folder_slug"])
        if os.path.exists(folder_path):
            shutil.rmtree(folder_path)
        db.execute("DELETE FROM animes WHERE id = ?", (anime_id,))
        db.commit()
        flash("Anime et fichiers associés supprimés définitivement.", "success")
    return redirect(url_for("admin.dashboard"))

@admin_bp.route("/anime/<int:anime_id>/episodes")
@admin_required
def manage_episodes(anime_id):
    db = get_db()
    anime = db.execute("SELECT * FROM animes WHERE id = ?", (anime_id,)).fetchone()
    if not anime:
        abort(404)

    episodes = db.execute("""
        SELECT * FROM episodes WHERE anime_id = ?
        ORDER BY season_number ASC, episode_number ASC
    """, (anime_id,)).fetchall()

    return render_template(
        "admin/episode_manage.html",
        anime=anime,
        episodes=episodes,
        today=date.today().isoformat()
    )

@admin_bp.route("/anime/<int:anime_id>/episodes/upload", methods=["POST"])
@admin_required
def upload_episode(anime_id):
    db = get_db()
    anime = db.execute("SELECT * FROM animes WHERE id = ?", (anime_id,)).fetchone()
    if not anime:
        return jsonify({"error": "Anime introuvable"}), 404

    season_num = request.form.get("season_number", type=int) or 1
    ep_num = request.form.get("episode_number", type=int)
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    pub_date = request.form.get("published_date") or date.today().isoformat()
    video_file = request.files.get("video_file")

    if not ep_num or not title:
        return jsonify({"error": "Numéro d'épisode et titre requis."}), 400

    slug, folder_path = get_anime_folder(anime_id)
    try:
        rel_video, file_size = save_video(video_file, folder_path, season_num, ep_num)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    full_video_rel = f"{slug}/{rel_video}"
    db.execute("""
        INSERT INTO episodes (anime_id, season_number, episode_number, title, description, video_path, file_size, published_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (anime_id, season_num, ep_num, title, description, full_video_rel, file_size, pub_date))
    db.commit()

    return jsonify({"success": True})

@admin_bp.route("/episode/<int:episode_id>/edit", methods=["POST"])
@admin_required
def edit_episode(episode_id):
    db = get_db()
    ep = db.execute("SELECT * FROM episodes WHERE id = ?", (episode_id,)).fetchone()
    if not ep:
        abort(404)

    season_num = request.form.get("season_number", type=int) or ep["season_number"]
    ep_num = request.form.get("episode_number", type=int) or ep["episode_number"]
    title = request.form.get("title", "").strip() or ep["title"]
    description = request.form.get("description", "").strip()
    pub_date = request.form.get("published_date") or ep["published_date"]

    db.execute("""
        UPDATE episodes
        SET season_number = ?, episode_number = ?, title = ?, description = ?, published_date = ?
        WHERE id = ?
    """, (season_num, ep_num, title, description, pub_date, episode_id))
    db.commit()
    flash("Épisode modifié.", "success")
    return redirect(url_for("admin.manage_episodes", anime_id=ep["anime_id"]))

@admin_bp.route("/episode/<int:episode_id>/delete", methods=["POST"])
@admin_required
def delete_episode(episode_id):
    db = get_db()
    ep = db.execute("SELECT * FROM episodes WHERE id = ?", (episode_id,)).fetchone()
    if ep:
        video_full = os.path.join(current_app.config["ANIME_MEDIA_ROOT"], ep["video_path"])
        if os.path.exists(video_full):
            os.remove(video_full)
        anime_id = ep["anime_id"]
        db.execute("DELETE FROM episodes WHERE id = ?", (episode_id,))
        db.commit()
        flash("Épisode supprimé.", "success")
        return redirect(url_for("admin.manage_episodes", anime_id=anime_id))
    return redirect(url_for("admin.dashboard"))