import asyncio
import json

from sqlalchemy.orm import Session

from . import crud, proxy
from .hf_service import get_embedding, cosine_similarity
from .log_helper import log_error


def build_user_profile(guest, remembered: list[str]) -> str:
    parts = [
        f"favorite artist or band: {guest.favorite_artist_or_band}",
        f"remembered artists: {', '.join(remembered)}" if remembered else "",
        f"preferred genre: {guest.preferred_genre}" if guest.preferred_genre else "",
        f"province: {guest.province}" if guest.province else "",
        f"plays instrument: {guest.plays_instrument}" if guest.plays_instrument else "",
        f"venue preference: {guest.venue_preference}" if guest.venue_preference else "",
        "interested in live music concerts and similar artists",
    ]
    return " | ".join(part for part in parts if part)


def build_event_text(event: dict) -> str:
    parts = [
        f"name: {event.get('name', '')}",
        f"venue: {event.get('venue', '')}",
        f"city: {event.get('city', '')}",
        f"date: {event.get('date', '')}",
    ]
    return " | ".join(part for part in parts if part)


def compute_rule_score(guest, remembered: list[str], event: dict) -> int:
    score = 0
    name = (event.get("name") or "").lower()
    city = (event.get("city") or "").lower()

    if guest.favorite_artist_or_band and guest.favorite_artist_or_band.lower() in name:
        score += 30

    for artist in remembered:
        if artist and artist.lower() in name:
            score += 15

    if guest.province and guest.province.lower() in city:
        score += 25

    return score


def get_recommendations_for_session(db: Session, session_id: str):
    guest = crud.get_guest_answer_by_session(db, session_id)
    if not guest:
        return []

    remembered = json.loads(guest.remembered_artists or "[]")

    async def fetch_all():
        tasks = [proxy.fetch_events_from_ticketmaster(guest.favorite_artist_or_band)]
        for artist in remembered[:2]:
            tasks.append(proxy.fetch_events_from_ticketmaster(artist))
        return await asyncio.gather(*tasks, return_exceptions=True)

    try:
        raw_events_list = asyncio.run(fetch_all())
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        raw_events_list = loop.run_until_complete(fetch_all())
        loop.close()
    except Exception:
        log_error("Errore nel recupero eventi da Ticketmaster")
        raw_events_list = []

    all_events = []
    seen = set()

    for events in raw_events_list:
        if isinstance(events, list):
            for event in events:
                key = (event.get("name"), event.get("date"), event.get("venue"))
                if key not in seen:
                    seen.add(key)
                    all_events.append(event)

    if not all_events:
        return []

    scored_events = []
    for event in all_events:
        rule_score = compute_rule_score(guest, remembered, event)
        scored_events.append({**event, "rule_score": rule_score})

    try:
        profile_text = build_user_profile(guest, remembered)
        profile_vec = get_embedding(profile_text)

        enriched = []
        for event in scored_events:
            event_text = build_event_text(event)
            event_vec = get_embedding(event_text)
            semantic_score = cosine_similarity(profile_vec, event_vec)
            semantic_score = max(0.0, min(1.0, semantic_score))
            rule_norm = min(event["rule_score"] / 70.0, 1.0)
            final_score = int(round((semantic_score * 0.75 + rule_norm * 0.25) * 100))

            enriched.append({
                "name": event.get("name"),
                "date": event.get("date"),
                "city": event.get("city"),
                "venue": event.get("venue"),
                "url": event.get("url"),
                "score": final_score
            })

        enriched.sort(key=lambda x: x["score"], reverse=True)
        return enriched[:10]

    except Exception:
        log_error("Errore nel calcolo embedding")
        fallback = []
        for event in scored_events:
            fallback.append({
                "name": event.get("name"),
                "date": event.get("date"),
                "city": event.get("city"),
                "venue": event.get("venue"),
                "url": event.get("url"),
                "score": event["rule_score"]
            })
        fallback.sort(key=lambda x: x["score"], reverse=True)
        return fallback[:10]