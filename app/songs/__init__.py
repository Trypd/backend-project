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
    raw_page = request.args.get("page")
    raw_per_page = request.args.get("per_page")
    field_errors = {}

    page = 1
    if raw_page is not None:
        try:
            page = int(raw_page)
            if page < 1:
                raise ValueError
        except (ValueError, TypeError):
            field_errors.setdefault("page", []).append("must be an integer >= 1")

    per_page = 10
    if raw_per_page is not None:
        try:
            per_page = int(raw_per_page)
            if per_page < 1 or per_page > 100:
                raise ValueError
        except (ValueError, TypeError):
            field_errors.setdefault("per_page", []).append("must be an integer between 1 and 100")

    if field_errors:
        return _error("VALIDATION_ERROR", "validation failed", 400, fields=field_errors)

    base_query = Song.query.filter_by(user_id=g.current_user_id).order_by(Song.id.asc())
    pg = db.paginate(base_query, page=page, per_page=per_page, error_out=False)

    return jsonify(
        {
            "data": {
                "items": [_song_dict(s) for s in pg.items],
                "page": pg.page,
                "per_page": pg.per_page,
                "total": pg.total,
                "pages": pg.pages,
            },
            "error": None,
        }
    ), 200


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
    field_errors = {}
    allowed = {"title", "artist", "bpm", "genre"}

    if not isinstance(data, dict) or not data:
        field_errors.setdefault("body", []).append("must be a non-empty JSON object")
    else:
        extra = set(data.keys()) - allowed
        if extra:
            field_errors.setdefault("body", []).append(f"fields not allowed: {', '.join(sorted(extra))}")

    new_title = data.get("title", song.title) if isinstance(data, dict) else song.title
    new_artist = data.get("artist", song.artist) if isinstance(data, dict) else song.artist
    new_bpm = data.get("bpm", song.bpm) if isinstance(data, dict) else song.bpm
    new_genre = data.get("genre", song.genre) if isinstance(data, dict) else song.genre

    if not isinstance(new_title, str) or not new_title.strip() or len(new_title.strip()) > 120:
        field_errors.setdefault("title", []).append("title must be a non-empty string up to 120 chars")
    else:
        new_title = new_title.strip()

    if not isinstance(new_artist, str) or not new_artist.strip() or len(new_artist.strip()) > 120:
        field_errors.setdefault("artist", []).append("artist must be a non-empty string up to 120 chars")
    else:
        new_artist = new_artist.strip()

    if new_bpm is not None and (isinstance(new_bpm, bool) or not isinstance(new_bpm, int) or new_bpm < 30 or new_bpm > 300):
        field_errors.setdefault("bpm", []).append("bpm must be an integer between 30 and 300")

    if new_genre is not None and (not isinstance(new_genre, str) or len(new_genre.strip()) > 60):
        field_errors.setdefault("genre", []).append("genre must be a string up to 60 chars")
    elif isinstance(new_genre, str):
        new_genre = new_genre.strip() or None

    if field_errors:
        return _error("VALIDATION_ERROR", "validation failed", 400, fields=field_errors)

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
