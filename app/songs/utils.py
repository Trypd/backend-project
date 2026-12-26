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
