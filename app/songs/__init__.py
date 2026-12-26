from flask import Blueprint, g, jsonify, request
from sqlalchemy.exc import IntegrityError

from ..auth.decorators import jwt_required
from ..errors import _error
from ..extensions import db
from ..models import Song

bp = Blueprint("songs", __name__)


def _song_dict(s):
    return {
        "id": s.id,
        "title": s.title,
        "artist": s.artist,
        "bpm": s.bpm,
        "genre": s.genre,
        "created_at": s.created_at.isoformat() if s.created_at else None,
        "user_id": s.user_id,
    }


@bp.post("/songs")
@jwt_required
def create_song():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error(
            "VALIDATION_ERROR",
            "request body must be a JSON object",
            400,
            fields={"body": ["must be a JSON object"]},
        )

    field_errors = {}

    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        field_errors.setdefault("title", []).append("title is required (1-120 chars)")
    elif len(title.strip()) > 120:
        field_errors.setdefault("title", []).append("title must be at most 120 chars")
    else:
        title = title.strip()

    artist = data.get("artist")
    if not isinstance(artist, str) or not artist.strip():
        field_errors.setdefault("artist", []).append("artist is required (1-120 chars)")
    elif len(artist.strip()) > 120:
        field_errors.setdefault("artist", []).append("artist must be at most 120 chars")
    else:
        artist = artist.strip()

    bpm = data.get("bpm")
    if bpm is not None and (isinstance(bpm, bool) or not isinstance(bpm, int) or bpm < 30 or bpm > 300):
        field_errors.setdefault("bpm", []).append("bpm must be an integer between 30 and 300")

    genre = data.get("genre")
    if genre is not None and (not isinstance(genre, str) or len(genre.strip()) > 60):
        field_errors.setdefault("genre", []).append("genre must be a string up to 60 chars")
    elif isinstance(genre, str):
        genre = genre.strip() or None

    if field_errors:
        return _error("VALIDATION_ERROR", "validation failed", 400, fields=field_errors)

    user_id = g.current_user_id
    if Song.query.filter_by(user_id=user_id, title=title, artist=artist).first() is not None:
        return _error("DUPLICATE_SONG", "you already added this song", 409)

    song = Song(title=title, artist=artist, bpm=bpm, genre=genre, user_id=user_id)
    db.session.add(song)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _error("DUPLICATE_SONG", "you already added this song", 409)

    db.session.refresh(song)
    return jsonify(_song_dict(song)), 201


@bp.get("/songs")
@jwt_required
def list_songs():
    rows = Song.query.filter_by(user_id=g.current_user_id).all()
    return jsonify([_song_dict(s) for s in rows]), 200


@bp.get("/songs/<int:song_id>")
@jwt_required
def get_song(song_id):
    song = db.session.get(Song, song_id)
    if song is None or song.user_id != g.current_user_id:
        return _error("NOT_FOUND", "song not found", 404)
    return jsonify(_song_dict(song)), 200


@bp.patch("/songs/<int:song_id>")
@jwt_required
def update_song(song_id):
    song = db.session.get(Song, song_id)
    if song is None or song.user_id != g.current_user_id:
        return _error("NOT_FOUND", "song not found", 404)

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return _error("VALIDATION_ERROR", "request body must be a non-empty JSON object", 400)

    allowed = {"title", "artist", "bpm", "genre"}
    extra = set(data.keys()) - allowed
    if extra:
        return _error("VALIDATION_ERROR", f"fields not allowed: {', '.join(sorted(extra))}", 400)

    new_title = song.title if "title" not in data else data["title"]
    new_artist = song.artist if "artist" not in data else data["artist"]
    new_bpm = song.bpm if "bpm" not in data else data["bpm"]
    new_genre = song.genre if "genre" not in data else data["genre"]

    if not isinstance(new_title, str) or not new_title.strip() or len(new_title.strip()) > 120:
        return _error("VALIDATION_ERROR", "title must be a non-empty string up to 120 chars", 400)
    if not isinstance(new_artist, str) or not new_artist.strip() or len(new_artist.strip()) > 120:
        return _error("VALIDATION_ERROR", "artist must be a non-empty string up to 120 chars", 400)
    new_title = new_title.strip()
    new_artist = new_artist.strip()

    if new_bpm is not None and (isinstance(new_bpm, bool) or not isinstance(new_bpm, int) or new_bpm < 30 or new_bpm > 300):
        return _error("VALIDATION_ERROR", "bpm must be an integer between 30 and 300", 400)
    if new_genre is not None and (not isinstance(new_genre, str) or len(new_genre.strip()) > 60):
        return _error("VALIDATION_ERROR", "genre must be a string up to 60 chars", 400)
    if isinstance(new_genre, str):
        new_genre = new_genre.strip() or None

    clash = Song.query.filter(
        Song.user_id == song.user_id,
        Song.title == new_title,
        Song.artist == new_artist,
        Song.id != song.id,
    ).first()
    if clash is not None:
        return _error("DUPLICATE_SONG", "you already added this song", 409)

    song.title = new_title
    song.artist = new_artist
    song.bpm = new_bpm
    song.genre = new_genre
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _error("DUPLICATE_SONG", "you already added this song", 409)
    db.session.refresh(song)
    return jsonify(_song_dict(song)), 200


@bp.delete("/songs/<int:song_id>")
@jwt_required
def delete_song(song_id):
    song = db.session.get(Song, song_id)
    if song is None or song.user_id != g.current_user_id:
        return _error("NOT_FOUND", "song not found", 404)
    db.session.delete(song)
    db.session.commit()
    return "", 204
