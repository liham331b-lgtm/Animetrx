import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(os.path.join(BASE_DIR, ".env"))

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-animetrx")
    ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD_HASH = os.getenv("ADMIN_PASSWORD_HASH")

    # Stockage indépendant du code source
    STORAGE_ROOT = os.getenv("STORAGE_ROOT") or os.path.join(BASE_DIR, "storage")
    DATABASE_PATH = os.path.join(STORAGE_ROOT, "database", "animetrx.db")
    ANIME_MEDIA_ROOT = os.path.join(STORAGE_ROOT, "anime")
    BACKUP_ROOT = os.path.join(STORAGE_ROOT, "backups")

    # Limite d'upload : 2 Go max par vidéo
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
    ALLOWED_VIDEO_EXTENSIONS = {"mp4", "webm"}

    # Sécurité de session
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"