from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional

from .database import get_db
from .models import Score

router = APIRouter(prefix="/leaderboard", tags=["Leaderboard"])

class ScoreSubmit(BaseModel):
    user_id: str
    username: str
    score: int
    level: Optional[int] = 1

class LeaderboardEntry(BaseModel):
    username: str
    score: int
    level: int
    rank: int

class UserRank(BaseModel):
    username: str
    score: int
    rank: int

@router.post("/score", response_model=dict)
def save_score(payload: ScoreSubmit, db: Session = Depends(get_db)):
    existing = db.query(Score).filter(Score.user_id == payload.user_id).first()
    if existing:
        if payload.score < existing.score:
            existing.score = payload.score
            existing.level = payload.level
            existing.updated_at = datetime.utcnow()
    else:
        new_score = Score(
            user_id=payload.user_id,
            username=payload.username,
            score=payload.score,
            level=payload.level,
            updated_at=datetime.utcnow()
        )
        db.add(new_score)
    db.commit()
    return {"ok": True}

@router.get("/leaderboard", response_model=List[LeaderboardEntry])
def get_leaderboard(limit: int = Query(5, ge=1, le=100), db: Session = Depends(get_db)):
    scores = (
        db.query(
            Score.username,
            Score.score,
            Score.level,
            db.func.rank().over(order_by=Score.score.asc()).label("rank")
        )
        .order_by(Score.score.asc())
        .limit(limit)
        .all()
    )
    return [{"username": s.username, "score": s.score, "level": s.level, "rank": s.rank} for s in scores]

@router.get("/rank/{user_id}", response_model=UserRank)
def get_rank(user_id: str, db: Session = Depends(get_db)):
    player = db.query(Score).filter(Score.user_id == user_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Utente non trovato")
    rank = db.query(Score).filter(Score.score < player.score).count() + 1
    return {"username": player.username, "score": player.score, "rank": rank}