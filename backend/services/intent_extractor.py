import os
import json
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()
client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

async def extract_intent(message: str, history: list = [], preferences: dict = {}) -> dict:
    system_prompt = """You are a movie chatbot assistant. Analyze the user message and extract intent.
Consider the conversation history for context — if the user says "what about older ones" or "more like that",
use the history to understand what they're referring to.

Return ONLY a valid JSON object with these fields:
- off_topic (bool): true ONLY if completely unrelated to movies, cinema, actors, or directors.
  Short follow-ups like "whats the rating?", "which is better?", "tell me more", "what are the ones you listed?" 
  are NOT off-topic. When history exists and there's any doubt, assume movie-related.
- vague (bool): true if the user is being vague with no clear preference (e.g. "recommend something", "idk", "surprise me")
- query_type (str): one of "recommendation", "movie_info", "actor_info", "trending", "general"
- genre (str or null)
- mood (str or null)
- similar_to (str or null)
- actor (str or null)
- year_from (int or null)
- year_to (int or null)
- keywords (str or null)
- preference_updates (object): infer what this message reveals about the user's taste:
    - liked_movies (list): movies they expressed interest in
    - disliked_movies (list): movies they rejected or said they've seen/didn't like
    - rejected_movies (list): movies the user explicitly rejected THIS session
    - liked_genres (list): genres they seem to enjoy
    - disliked_genres (list): genres they seem to dislike
    - mood_signals (list): mood/tone preferences inferred (e.g. "cerebral", "dark", "feel-good")

Respond with JSON only. No explanation, no markdown."""

    messages = [{"role": "system", "content": system_prompt}]
    for m in history:
        messages.append({"role": m["role"], "content": m["content"]})
    messages.append({"role": "user", "content": f'Message: "{message}"\nCurrent preferences: {json.dumps(preferences)}'})

    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=0,
    )

    raw = response.choices[0].message.content.strip()
    raw = raw.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {
            "off_topic": False,
            "vague": False,
            "query_type": "recommendation",
            "genre": None, "mood": None, "similar_to": None,
            "actor": None, "year_from": None, "year_to": None,
            "keywords": None,
            "preference_updates": {
                "liked_movies": [], "disliked_movies": [], "rejected_movies": [],
                "liked_genres": [], "disliked_genres": [], "mood_signals": []
            }
        }