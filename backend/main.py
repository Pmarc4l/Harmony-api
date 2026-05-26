from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from . import auth, crud, schemas, services
from .database import Base, engine, get_db
from .log_helper import log_info, log_exception
from .security import verify_password, hash_password
from .leaderboard import router as leaderboard_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Concert Compass MVP")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(leaderboard_router)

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


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    log_exception(f"Errore imprevisto: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Errore interno del server."}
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


@app.delete("/favorites/{favorite_id}", status_code=204)
def delete_favorite(
    favorite_id: int,
    current_email: str = Depends(get_current_user_email),
    db: Session = Depends(get_db)
):
    fav = db.query(crud.models.Favorite).filter(
        crud.models.Favorite.id == favorite_id,
        crud.models.Favorite.user_email == current_email
    ).first()
    if not fav:
        raise HTTPException(status_code=404, detail="Preferito non trovato.")
    db.delete(fav)
    db.commit()
    return Response(status_code=204)


@app.put("/profile")
def update_profile(
    payload: schemas.ProfileUpdate,
    current_email: str = Depends(get_current_user_email),
    db: Session = Depends(get_db)
):
    user = crud.get_user_by_email(db, current_email)
    if not user:
        raise HTTPException(status_code=404, detail="Utente non trovato.")
    if payload.name is not None:
        user.name = payload.name
    if payload.surname is not None:
        user.surname = payload.surname
    if payload.password is not None:
        user.password = hash_password(payload.password)
    db.commit()
    return {"message": "Profilo aggiornato con successo."}


@app.post("/register", response_model=schemas.UserRead)
def register(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    existing = crud.get_user_by_email(db, payload.email)
    if existing:
        raise HTTPException(status_code=409, detail="Email già registrata.")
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
    if not user or not verify_password(payload.password, user.password):
        raise HTTPException(status_code=401, detail="Email o password non validi.")
    token = auth.create_user_token(user.id, user.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "email": user.email,
        "name": user.name
    }


@app.post("/api/game/discount")
def generate_game_discount():
    return {
        "discount_code": "EVENTS-TOP-2026",
        "discount_percentage": 20,
        "message": "Complimenti! Hai sconfitto i disturbatori."
    }


log_info("Applicazione avviata")