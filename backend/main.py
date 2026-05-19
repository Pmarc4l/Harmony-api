from fastapi import FastAPI, Depends, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from . import auth, crud, schemas, services
from .database import Base, engine, get_db


Base.metadata.create_all(bind=engine)

app = FastAPI(title="Concert Compass MVP")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    errors = []
    for err in exc.errors():
        field = " -> ".join(str(x) for x in err.get("loc", []))
        errors.append({
            "field": field,
            "message": err.get("msg", "Valore non valido")
        })
    return JSONResponse(
        status_code=422,
        content={"detail": "Errori di validazione.", "errors": errors}
    )


def get_current_payload(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    token = credentials.credentials
    payload = auth.verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Token non valido o scaduto.")
    return payload


def get_current_user_email(payload: dict = Depends(get_current_payload)):
    if payload.get("type") != "user":
        raise HTTPException(status_code=403, detail="Token utente richiesto.")
    email = payload.get("email")
    if not email:
        raise HTTPException(status_code=401, detail="Token non valido.")
    return email


def get_current_guest_session(payload: dict = Depends(get_current_payload)):
    if payload.get("type") != "guest":
        raise HTTPException(status_code=403, detail="Token guest richiesto.")
    session_id = payload.get("session_id")
    if not session_id:
        raise HTTPException(status_code=401, detail="Token non valido.")
    return session_id


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/guest-answers", response_model=schemas.TokenResponse)
def save_guest_answers(payload: schemas.GuestAnswerCreate, db: Session = Depends(get_db)):
    try:
        crud.save_guest_answer(db, payload)
        token = auth.create_guest_token(payload.session_id)
        return {
            "access_token": token,
            "token_type": "bearer"
        }
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Sessione già presente.")
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Errore interno del server.")


@app.get("/recommendations", response_model=list[schemas.RecommendationResponse])
def recommendations(
    session_id: str = Depends(get_current_guest_session),
    db: Session = Depends(get_db)
):
    try:
        results = services.get_recommendations_for_session(db, session_id)
        if not results:
            raise HTTPException(status_code=404, detail="Nessun evento trovato.")
        return results
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Errore interno del server.")


@app.get("/events")
def get_events(db: Session = Depends(get_db)):
    try:
        return crud.get_all_events(db)
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Errore interno del server.")


@app.post("/favorites", response_model=schemas.FavoriteRead)
def add_favorite(
    payload: schemas.FavoriteCreate,
    current_email: str = Depends(get_current_user_email),
    db: Session = Depends(get_db)
):
    if payload.user_email != current_email:
        raise HTTPException(status_code=403, detail="Email non autorizzata per questo token.")
    return crud.add_favorite(db, payload)


@app.get("/favorites/me", response_model=list[schemas.FavoriteRead])
def get_my_favorites(
    current_email: str = Depends(get_current_user_email),
    db: Session = Depends(get_db)
):
    return crud.get_favorites(db, current_email)


@app.post("/register", response_model=schemas.UserRead)
def register(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    existing = crud.get_user_by_email(db, payload.email)
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered.")
    return crud.create_user(
        db,
        payload.name,
        payload.surname,
        payload.email,
        payload.password
    )


@app.post("/login", response_model=schemas.LoginResponse)
def login(payload: schemas.UserLogin, db: Session = Depends(get_db)):
    user = crud.get_user_by_email(db, payload.email)

    if not user or user.password != payload.password:
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    token = auth.create_user_token(user.id, user.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "email": user.email,
        "name": user.name
    }