import os
from functools import wraps
from flask import abort, current_app, redirect, session, url_for
from werkzeug.utils import secure_filename

def allowed_file(filename, allowed_set):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_set

def get_anime_folder(anime_id):
    slug = f"anime_{anime_id:03d}"
    path = os.path.join(current_app.config["ANIME_MEDIA_ROOT"], slug)
    os.makedirs(path, exist_ok=True)
    return slug, path

def save_image(file_obj, folder_path, prefix):
    if not file_obj or file_obj.filename == "":
        return None
    if not allowed_file(file_obj.filename, current_app.config["ALLOWED_IMAGE_EXTENSIONS"]):
        raise ValueError("Format d'image non autorisé (JPG, PNG, WEBP uniquement).")
    ext = file_obj.filename.rsplit(".", 1)[1].lower()
    filename = secure_filename(f"{prefix}.{ext}")
    full_path = os.path.join(folder_path, filename)
    file_obj.save(full_path)
    return filename

def save_video(file_obj, anime_folder_path, season_num, ep_num):
    if not file_obj or file_obj.filename == "":
        raise ValueError("Aucun fichier vidéo sélectionné.")
    if not allowed_file(file_obj.filename, current_app.config["ALLOWED_VIDEO_EXTENSIONS"]):
        raise ValueError("Format vidéo non autorisé (MP4 ou WebM uniquement).")

    season_dir_name = f"season_{int(season_num)}"
    season_path = os.path.join(anime_folder_path, season_dir_name)
    os.makedirs(season_path, exist_ok=True)

    ext = file_obj.filename.rsplit(".", 1)[1].lower()
    filename = secure_filename(f"episode_{int(ep_num):03d}.{ext}")
    full_path = os.path.join(season_path, filename)
    file_obj.save(full_path)
    size = os.path.getsize(full_path)
    return f"{season_dir_name}/{filename}", size

def get_storage_stats(root_path):
    total_size = 0
    file_count = 0
    if os.path.exists(root_path):
        for dirpath, _, filenames in os.walk(root_path):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                if os.path.isfile(fp):
                    total_size += os.path.getsize(fp)
                    file_count += 1
    return file_count, round(total_size / (1024 * 1024), 2)

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("is_admin_authenticated"):
            return redirect(url_for("admin.login"))
        return f(*args, **kwargs)
    return decorated