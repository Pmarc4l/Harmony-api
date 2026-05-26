from datetime import datetime, date
from sqlalchemy import Column, Integer, String, Float, ForeignKey, Date, Text, DateTime
from sqlalchemy.orm import relationship

from .database import Base


class GuestAnswer(Base):
    __tablename__ = "guest_answers"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), unique=True, index=True, nullable=False)
    user_email = Column(String(255), ForeignKey("users.email"), nullable=True)
    remembered_artists = Column(Text, nullable=False)
    preferred_genre = Column(String(120), nullable=False)
    interested_date = Column(Date, nullable=False)
    province = Column(String(120), index=True, nullable=False)
    plays_instrument = Column(String(10), nullable=False)
    venue_preference = Column(String(20), nullable=False)
    favorite_artist_or_band = Column(String(255), nullable=False)
    user = relationship("User", back_populates="answers")


class Artist(Base):
    __tablename__ = "artists"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), unique=True, index=True, nullable=False)
    main_genre = Column(String(120), index=True, nullable=False)
    secondary_genre = Column(String(120), nullable=True)
    popularity = Column(Integer, default=0)
    similar_artists = Column(Text, nullable=True)

    events = relationship("Event", back_populates="artist")


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), index=True, nullable=False)
    artist_id = Column(Integer, ForeignKey("artists.id"), nullable=False)
    venue = Column(String(255), nullable=False)
    city = Column(String(120), index=True, nullable=False)
    province = Column(String(120), index=True, nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    date = Column(Date, index=True, nullable=False)
    event_type = Column(String(20), index=True, nullable=False)
    embedding = Column(Text, nullable=True)

    artist = relationship("Artist", back_populates="events")


class Favorite(Base):
    __tablename__ = "favorites"

    id = Column(Integer, primary_key=True, index=True)
    user_email = Column(String(255), ForeignKey("users.email"), nullable=False)
    event_name = Column(String(255), nullable=False)
    event_date = Column(String(50), nullable=True)
    event_venue = Column(String(255), nullable=True)
    event_city = Column(String(120), nullable=True)
    user = relationship("User", back_populates="favorites")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    surname = Column(String(150), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password = Column(String(255), nullable=False)
    answers = relationship("GuestAnswer", back_populates="user")
    favorites = relationship("Favorite", back_populates="user")


class Score(Base):
    __tablename__ = "scores"

    user_id = Column(String, primary_key=True, unique=True, nullable=False)
    username = Column(String, nullable=False)
    score = Column(Integer, nullable=False)
    level = Column(Integer, default=1)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)