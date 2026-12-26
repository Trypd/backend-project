from flask import Flask
from config import DevelopmentConfig, TestingConfig, ProductionConfig
from .extensions import db, migrate

config_map = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def create_app(config_name="development"):
    app = Flask(__name__)
    app.config.from_object(config_map.get(config_name, DevelopmentConfig)())
    db.init_app(app)
    migrate.init_app(app, db)

    from . import models  # noqa: F401  (ensures models are registered on db.metadata for migrations)
    from .main import bp as main_bp
    app.register_blueprint(main_bp)

    from .auth import bp as auth_bp
    app.register_blueprint(auth_bp, url_prefix="/auth")

    from .songs import bp as songs_bp
    app.register_blueprint(songs_bp)

    from .cli import register_cli
    register_cli(app)

    from .errors import register_error_handlers
    register_error_handlers(app)

    return app
