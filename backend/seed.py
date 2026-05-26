import json
from datetime import date

from .database import Base, SessionLocal, engine
from .models import Artist, Event
from .hf_service import get_embedding

Base.metadata.create_all(bind=engine)


def build_event_text(event: Event) -> str:
    return (
        f"title: {event.title} | "
        f"venue: {event.venue} | "
        f"city: {event.city} | "
        f"province: {event.province} | "
        f"type: {event.event_type}"
    )


def seed():
    db = SessionLocal()
    try:
        if db.query(Artist).first():
            print("Seed già presente.")
            return

        artists = [
            Artist(
                name="Muse",
                main_genre="Rock",
                secondary_genre="Alternative",
                popularity=90,
                similar_artists="Radiohead,Coldplay"
            ),
            Artist(
                name="Coldplay",
                main_genre="Pop Rock",
                secondary_genre="Alternative",
                popularity=95,
                similar_artists="Muse,Keane"
            ),
            Artist(
                name="Maneskin",
                main_genre="Rock",
                secondary_genre="Alternative Rock",
                popularity=98,
                similar_artists="Queen,Arctic Monkeys"
            ),
        ]
        db.add_all(artists)
        db.commit()

        for artist in artists:
            db.refresh(artist)

        events = [
            Event(
                title="Muse Live in Milano",
                artist_id=artists[0].id,
                venue="Mediolanum Forum",
                city="Milano",
                province="Milano",
                latitude=45.4064,
                longitude=9.1505,
                date=date(2026, 7, 20),
                event_type="concerti",
            ),
            Event(
                title="Coldplay Live in Roma",
                artist_id=artists[1].id,
                venue="Stadio Olimpico",
                city="Roma",
                province="Roma",
                latitude=41.9339,
                longitude=12.4547,
                date=date(2026, 8, 5),
                event_type="concerti",
            ),
            Event(
                title="Maneskin Special Show",
                artist_id=artists[2].id,
                venue="Unipol Arena",
                city="Bologna",
                province="Bologna",
                latitude=44.5510,
                longitude=11.2715,
                date=date(2026, 7, 1),
                event_type="concerti",
            ),
        ]

        for event in events:
            embedding = get_embedding(build_event_text(event))
            event.embedding = json.dumps(embedding)

        db.add_all(events)
        db.commit()

        print("Seed completato.")

    finally:
        db.close()


if __name__ == "__main__":
    seed()