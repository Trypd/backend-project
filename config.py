import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    DEBUG = False
    TESTING = False
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    def __init__(self):
        self.SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///dev.db")
        self.JWT_SECRET = os.environ.get("JWT_SECRET")
        self.JWT_ACCESS_LIFETIME_MINUTES = int(os.environ.get("JWT_ACCESS_LIFETIME_MINUTES", "15"))


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True

    def __init__(self):
        super().__init__()
        self.SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


class ProductionConfig(Config):
    def __init__(self):
        super().__init__()
        uri = os.environ.get("DATABASE_URL")
        if not uri:
            raise RuntimeError("DATABASE_URL must be set for production")
        secret = os.environ.get("JWT_SECRET")
        if not secret:
            raise RuntimeError("JWT_SECRET must be set for production")
        self.SQLALCHEMY_DATABASE_URI = uri
        self.JWT_SECRET = secret
        self.SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}
