import json

from sqlalchemy.orm import Session

from . import models, schemas
from .security import hash_password


def save_guest_answer(db: Session, payload: schemas.GuestAnswerCreate):
    existing = db.query(models.GuestAnswer).filter(
        models.GuestAnswer.session_id == payload.session_id
    ).first()

    if existing:
        db.delete(existing)
        db.commit()

    item = models.GuestAnswer(
        session_id=payload.session_id,
        user_email=payload.user_email,
        remembered_artists=json.dumps(payload.remembered_artists, ensure_ascii=False),
        preferred_genre=payload.preferred_genre,
        interested_date=payload.interested_date,
        province=payload.province,
        plays_instrument=payload.plays_instrument,
        venue_preference=payload.venue_preference,
        favorite_artist_or_band=payload.favorite_artist_or_band,
    )

    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def get_guest_answer_by_session(db: Session, session_id: str):
    return db.query(models.GuestAnswer).filter(
        models.GuestAnswer.session_id == session_id
    ).first()


def get_all_events(db: Session):
    return db.query(models.Event).all()


def add_favorite(db: Session, payload: schemas.FavoriteCreate):
    favorite = models.Favorite(
        user_email=payload.user_email,
        event_name=payload.event_name,
        event_date=payload.event_date,
        event_venue=payload.event_venue,
        event_city=payload.event_city
    )
    db.add(favorite)
    db.commit()
    db.refresh(favorite)
    return favorite


def get_favorites(db: Session, user_email: str):
    return db.query(models.Favorite).filter(
        models.Favorite.user_email == user_email
    ).all()


def create_user(db: Session, name: str, surname: str, email: str, password: str):
    user = models.User(
        name=name,
        surname=surname,
        email=email,
        password=hash_password(password)
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(
        models.User.email == email
    ).first()


def get_user_by_id(db: Session, user_id: int):
    return db.query(models.User).filter(
        models.User.id == user_id
    ).first()