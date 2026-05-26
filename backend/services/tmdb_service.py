import os
import httpx
from dotenv import load_dotenv

load_dotenv()
TMDB_KEY = os.getenv("TMDB_API_KEY")
BASE = "https://api.themoviedb.org/3"

GENRE_MAP = {
    "action": 28, "adventure": 12, "comedy": 35, "crime": 80,
    "documentary": 99, "drama": 18, "fantasy": 14, "horror": 27,
    "romance": 10749, "sci-fi": 878, "thriller": 53, "animation": 16,
}

async def fetch_movie_info(query: str) -> dict | None:
    try:
        async with httpx.AsyncClient() as client:
            r = await client.get(f"{BASE}/search/movie", params={
                "api_key": TMDB_KEY,
                "query": query
            })
            results = r.json().get("results", [])
            if not results:
                return None

            movie_id = results[0]["id"]
            r2 = await client.get(f"{BASE}/movie/{movie_id}", params={
                "api_key": TMDB_KEY,
                "append_to_response": "credits"
            })
            return r2.json()
    except Exception:
        return None


async def fetch_actor_info(query: str) -> dict | None:
    try:
        async with httpx.AsyncClient() as client:
            r = await client.get(f"{BASE}/search/person", params={
                "api_key": TMDB_KEY,
                "query": query
            })
            results = r.json().get("results", [])
            if not results:
                return None

            person_id = results[0]["id"]
            r2 = await client.get(f"{BASE}/person/{person_id}", params={
                "api_key": TMDB_KEY,
                "append_to_response": "movie_credits"
            })
            return r2.json()
    except Exception:
        return None


async def fetch_movies(intent: dict) -> list:
    try:
        async with httpx.AsyncClient() as client:

            if intent.get("query_type") == "trending":
                r = await client.get(f"{BASE}/trending/movie/week", params={"api_key": TMDB_KEY})
                return r.json().get("results", [])[:8]

            if intent.get("similar_to"):
                r = await client.get(f"{BASE}/search/movie", params={
                    "api_key": TMDB_KEY,
                    "query": intent["similar_to"]
                })
                results = r.json().get("results", [])
                if results:
                    movie_id = results[0]["id"]
                    r2 = await client.get(f"{BASE}/movie/{movie_id}/recommendations", params={"api_key": TMDB_KEY})
                    return r2.json().get("results", [])[:8]

            if intent.get("actor"):
                r = await client.get(f"{BASE}/search/person", params={
                    "api_key": TMDB_KEY,
                    "query": intent["actor"]
                })
                people = r.json().get("results", [])
                if people:
                    person_id = people[0]["id"]
                    r2 = await client.get(f"{BASE}/person/{person_id}/movie_credits", params={"api_key": TMDB_KEY})
                    cast = r2.json().get("cast", [])
                    return sorted(cast, key=lambda x: x.get("popularity", 0), reverse=True)[:8]

            params = {"api_key": TMDB_KEY, "sort_by": "vote_average.desc", "vote_count.gte": 500}

            if intent.get("genre") and intent["genre"].lower() in GENRE_MAP:
                params["with_genres"] = GENRE_MAP[intent["genre"].lower()]

            if intent.get("year_from"):
                params["primary_release_date.gte"] = f"{intent['year_from']}-01-01"

            if intent.get("year_to"):
                params["primary_release_date.lte"] = f"{intent['year_to']}-12-31"

            if intent.get("keywords"):
                params["query"] = intent["keywords"]
                r = await client.get(f"{BASE}/search/movie", params=params)
            else:
                r = await client.get(f"{BASE}/discover/movie", params=params)

            return r.json().get("results", [])[:8]
    except Exception:
        return []
