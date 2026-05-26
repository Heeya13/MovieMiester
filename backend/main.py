import time
import json
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Dict, Any
from services.intent_extractor import extract_intent
from services.tmdb_service import fetch_movies, fetch_movie_info, fetch_actor_info
from services.response_formatter import (
    stream_format_response, stream_movie_info, stream_actor_info,
)
from services.preference_manager import update_preferences
from services.logger import log_conversation


def extract_mentioned_titles(movies: list) -> list:
    return [m.get("title") for m in movies if m.get("title")]


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class Message(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    message: str
    history: List[Message] = []
    preferences: Dict[str, Any] = {}


@app.post("/chat")
async def chat(req: ChatRequest):
    async def generate():
        start = time.time()
        history = [m.model_dump() for m in req.history]
        preferences = req.preferences

        intent = await extract_intent(req.message, history, preferences)

        def sse(data: dict) -> str:
            return f"data: {json.dumps(data)}\n\n"

        if intent.get("off_topic"):
            reply = "I'm Movie Meister — I only talk about movies! 🎬 Ask me for recommendations, actor info, or anything cinema-related."
            yield sse({"token": reply, "done": False})
            log_conversation(
                user_message=req.message,
                history=history,
                extracted_intent=intent,
                tmdb_results=[],
                final_reply=reply,
                duration_ms=(time.time() - start) * 1000,
                off_topic=True,
            )
            yield sse({"done": True, "preferences": preferences})
            return

        updated_preferences = update_preferences(preferences, intent.get("preference_updates", {}))

        # Movie info query
        if intent.get("query_type") == "movie_info":
            query = intent.get("similar_to") or intent.get("keywords") or req.message
            movie = await fetch_movie_info(query)
            full_reply = ""
            if movie:
                async for token in stream_movie_info(req.message, movie, history):
                    full_reply += token
                    yield sse({"token": token, "done": False})
            else:
                full_reply = "I couldn't find that movie in the database. Could you check the title?"
                yield sse({"token": full_reply, "done": False})
            log_conversation(
                user_message=req.message,
                history=history,
                extracted_intent=intent,
                tmdb_results=[movie] if movie else [],
                final_reply=full_reply,
                duration_ms=(time.time() - start) * 1000,
            )
            yield sse({"done": True, "preferences": updated_preferences})
            return

        # Actor/director info query
        if intent.get("query_type") == "actor_info":
            query = intent.get("actor") or intent.get("keywords") or req.message
            person = await fetch_actor_info(query)
            full_reply = ""
            if person:
                async for token in stream_actor_info(req.message, person, history):
                    full_reply += token
                    yield sse({"token": token, "done": False})
            else:
                full_reply = "I couldn't find that person in the database. Could you check the name?"
                yield sse({"token": full_reply, "done": False})
            log_conversation(
                user_message=req.message,
                history=history,
                extracted_intent=intent,
                tmdb_results=[],
                final_reply=full_reply,
                duration_ms=(time.time() - start) * 1000,
            )
            yield sse({"done": True, "preferences": updated_preferences})
            return

        # Vague with no preferences yet
        if intent.get("vague") and not any(updated_preferences.values()):
            full_reply = ""
            async for token in stream_format_response(req.message, intent, [], history, updated_preferences):
                full_reply += token
                yield sse({"token": token, "done": False})
            yield sse({"done": True, "preferences": updated_preferences})
            return

        # Recommendation
        movies = await fetch_movies(intent)
        full_reply = ""
        async for token in stream_format_response(req.message, intent, movies, history, updated_preferences):
            full_reply += token
            yield sse({"token": token, "done": False})

        newly_recommended = extract_mentioned_titles(movies)
        for title in newly_recommended:
            if title not in updated_preferences.get("recommended_movies", []):
                updated_preferences.setdefault("recommended_movies", []).append(title)

        log_conversation(
            user_message=req.message,
            history=history,
            extracted_intent=intent,
            tmdb_results=movies,
            final_reply=full_reply,
            duration_ms=(time.time() - start) * 1000,
        )
        yield sse({"done": True, "preferences": updated_preferences})

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
