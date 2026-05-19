import os

import httpx
from dotenv import load_dotenv

load_dotenv()

TICKETMASTER_API_KEY = os.getenv("TICKETMASTER_API_KEY", "")
BANDSINTOWN_APP_ID = os.getenv("BANDSINTOWN_APP_ID", "concert-compass")


async def fetch_events_from_ticketmaster(keyword: str):
    if not TICKETMASTER_API_KEY:
        return []

    url = "https://app.ticketmaster.com/discovery/v2/events.json"
    params = {
        "apikey": TICKETMASTER_API_KEY,
        "countryCode": "IT",
        "keyword": keyword,
        "size": 20
    }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, params=params, timeout=10.0)
            response.raise_for_status()
            data = response.json()
            events = data.get("_embedded", {}).get("events", [])

            result = []
            for e in events:
                venue = e.get("_embedded", {}).get("venues", [{}])[0]
                result.append({
                    "name": e.get("name"),
                    "date": e.get("dates", {}).get("start", {}).get("localDate"),
                    "city": venue.get("city", {}).get("name"),
                    "venue": venue.get("name"),
                    "url": e.get("url")
                })
            return result
        except httpx.HTTPError:
            return []


async def fetch_events_from_bandsintown(artist_name: str):
    url = f"https://rest.bandsintown.com/artists/{artist_name}/events"
    params = {
        "app_id": BANDSINTOWN_APP_ID,
        "date": "upcoming"
    }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, params=params, timeout=10.0)
            response.raise_for_status()
            events = response.json()

            if not isinstance(events, list):
                return []

            result = []
            for e in events:
                venue = e.get("venue", {})
                result.append({
                    "name": e.get("title") or artist_name,
                    "date": (e.get("datetime") or "")[:10],
                    "city": venue.get("city"),
                    "venue": venue.get("name"),
                    "url": e.get("url", "")
                })
            return result
        except httpx.HTTPError:
            return []