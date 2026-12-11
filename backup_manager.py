import os
import shutil
import sys
from datetime import datetime

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
STORAGE_DIR = os.path.join(BASE_DIR, "storage")
BACKUP_DIR = os.path.join(STORAGE_DIR, "backups")
DB_PATH = os.path.join(STORAGE_DIR, "database", "animetrx.db")
ANIME_DIR = os.path.join(STORAGE_DIR, "anime")

def create_backup():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    target = os.path.join(BACKUP_DIR, f"backup_{timestamp}")
    os.makedirs(target, exist_ok=True)

    if os.path.exists(DB_PATH):
        shutil.copy2(DB_PATH, os.path.join(target, "animetrx.db"))
    if os.path.exists(ANIME_DIR):
        shutil.copytree(ANIME_DIR, os.path.join(target, "anime"))

    print(f"[SUCCÈS] Sauvegarde créée dans : {target}")

def restore_backup(backup_name):
    source = os.path.join(BACKUP_DIR, backup_name)
    if not os.path.exists(source):
        print(f"[ERREUR] Sauvegarde introuvable : {source}")
        return

    src_db = os.path.join(source, "animetrx.db")
    src_anime = os.path.join(source, "anime")

    if os.path.exists(src_db):
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        shutil.copy2(src_db, DB_PATH)

    if os.path.exists(src_anime):
        if os.path.exists(ANIME_DIR):
            shutil.rmtree(ANIME_DIR)
        shutil.copytree(src_anime, ANIME_DIR)

    print(f"[SUCCÈS] Restauration terminée depuis : {backup_name}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python backup_manager.py [backup | restore <nom_dossier_backup>]")
    elif sys.argv[1] == "backup":
        create_backup()
    elif sys.argv[1] == "restore" and len(sys.argv) == 3:
        restore_backup(sys.argv[2])
    else:
        print("Commande invalide.")