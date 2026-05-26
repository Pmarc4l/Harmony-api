from datetime import date

from pydantic import BaseModel, Field, field_validator

from .provinces import validate_province


class GuestAnswerCreate(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    user_email: str | None = Field(default=None, max_length=255)
    remembered_artists: list[str] = Field(min_length=4, max_length=4)
    preferred_genre: str = Field(min_length=1, max_length=120)
    interested_date: date
    province: str = Field(min_length=2, max_length=120)
    plays_instrument: str
    venue_preference: str
    favorite_artist_or_band: str = Field(min_length=1, max_length=255)

    @field_validator("session_id", "preferred_genre", "favorite_artist_or_band")
    @classmethod
    def not_blank(cls, value: str):
        value = value.strip()
        if not value:
            raise ValueError("Campo obbligatorio.")
        return value

    @field_validator("remembered_artists")
    @classmethod
    def validate_artists(cls, value: list[str]):
        cleaned = [item.strip() for item in value if item and item.strip()]
        if len(cleaned) != 4:
            raise ValueError("Devi inserire esattamente 4 nomi.")
        return cleaned

    @field_validator("province")
    @classmethod
    def normalize_province(cls, value: str):
        return validate_province(value)

    @field_validator("plays_instrument")
    @classmethod
    def validate_instrument(cls, value: str):
        normalized = value.strip().lower()
        if normalized not in {"si", "no"}:
            raise ValueError("Inserisci 'si' o 'no'.")
        return normalized

    @field_validator("venue_preference")
    @classmethod
    def validate_venue_preference(cls, value: str):
        normalized = value.strip().lower()
        if normalized not in {"concerti", "club"}:
            raise ValueError("Inserisci 'concerti' o 'club'.")
        return normalized


class GuestAnswerRead(BaseModel):
    id: int
    session_id: str
    user_email: str | None = None
    remembered_artists: str
    preferred_genre: str
    interested_date: date
    province: str
    plays_instrument: str
    venue_preference: str
    favorite_artist_or_band: str

    model_config = {"from_attributes": True}


class RecommendationResponse(BaseModel):
    name: str | None = None
    date: str | None = None
    city: str | None = None
    venue: str | None = None
    url: str | None = None
    score: int


class FavoriteCreate(BaseModel):
    user_email: str
    event_name: str
    event_date: str | None = None
    event_venue: str | None = None
    event_city: str | None = None


class FavoriteRead(BaseModel):
    id: int
    user_email: str
    event_name: str
    event_date: str | None = None
    event_venue: str | None = None
    event_city: str | None = None

    model_config = {"from_attributes": True}


class UserCreate(BaseModel):
    name: str
    surname: str
    email: str
    password: str


class UserLogin(BaseModel):
    email: str
    password: str


class UserRead(BaseModel):
    id: int
    name: str
    surname: str
    email: str

    model_config = {"from_attributes": True}


class ProfileUpdate(BaseModel):
    name: str | None = None
    surname: str | None = None
    password: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    email: str
    name: str