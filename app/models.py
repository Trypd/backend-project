from werkzeug.security import check_password_hash

from .extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now(), nullable=False)

    def verify_password(self, candidate):
        if not isinstance(candidate, str) or not self.password_hash:
            return False
        return check_password_hash(self.password_hash, candidate)
