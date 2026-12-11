import os
from flask import Flask
from .config import Config
from .database import close_db, init_db

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Création sécurisée des répertoires de stockage sans jamais écraser l'existant
    os.makedirs(app.config["ANIME_MEDIA_ROOT"], exist_ok=True)
    os.makedirs(app.config["BACKUP_ROOT"], exist_ok=True)
    os.makedirs(os.path.dirname(app.config["DATABASE_PATH"]), exist_ok=True)

    init_db(app)
    app.teardown_appcontext(close_db)

    from .routes.public import public_bp
    from .routes.admin import admin_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(admin_bp, url_prefix="/trx-control")

    return app