from werkzeug.security import check_password_hash

from .extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user", server_default="user")
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now(), nullable=False)

    songs = db.relationship("Song", back_populates="owner", lazy=True, cascade="all, delete-orphan")

    def verify_password(self, candidate):
        if not isinstance(candidate, str) or not self.password_hash:
            return False
        return check_password_hash(self.password_hash, candidate)

class Song(db.Model):
    __tablename__ = "songs"
    __table_args__ = (
        db.UniqueConstraint("user_id", "title", "artist", name="uq_song_user_title_artist"),
    )

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    artist = db.Column(db.String(120), nullable=False)
    bpm = db.Column(db.Integer, nullable=True)
    genre = db.Column(db.String(60), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now(), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    owner = db.relationship("User", back_populates="songs")
