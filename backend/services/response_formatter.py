import os
from openai import AsyncOpenAI
from dotenv import load_dotenv
from services.preference_manager import preferences_to_prompt

load_dotenv()
client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

async def format_movie_info(message: str, movie: dict, history: list = []) -> str:
    credits = movie.get("credits", {})
    directors = [c["name"] for c in credits.get("crew", []) if c.get("job") == "Director"]
    cast = [c["name"] for c in credits.get("cast", [])[:6]]

    movie_data = f"""
Title: {movie.get('title')}
Release date: {movie.get('release_date', 'N/A')}
Rating: {movie.get('vote_average', 'N/A')}/10 ({movie.get('vote_count', 0)} votes)
Runtime: {movie.get('runtime', 'N/A')} minutes
Genres: {', '.join(g['name'] for g in movie.get('genres', []))}
Director(s): {', '.join(directors) if directors else 'N/A'}
Cast: {', '.join(cast) if cast else 'N/A'}
Overview: {movie.get('overview', 'N/A')}
Tagline: {movie.get('tagline', '')}
"""

    messages = [
        {"role": "system", "content": """You are Movie Meister, a knowledgeable movie expert.
Answer the user's question about this movie naturally and conversationally.
Use the data provided — don't invent anything.
Keep it warm and engaging, like a movie-loving friend sharing what they know."""}
    ]
    for m in history:
        messages.append({"role": m["role"], "content": m["content"]})
    messages.append({"role": "user", "content": f'User asked: "{message}"\n\nMovie data:\n{movie_data}'})

    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=0.6,
    )
    return response.choices[0].message.content.strip()


async def format_actor_info(message: str, person: dict, history: list = []) -> str:
    known_for = [
        m.get("title") for m in
        sorted(person.get("movie_credits", {}).get("cast", []),
               key=lambda x: x.get("popularity", 0), reverse=True)[:8]
        if m.get("title")
    ]

    person_data = f"""
Name: {person.get('name')}
Known for: {person.get('known_for_department', 'N/A')}
Birthday: {person.get('birthday', 'N/A')}
Place of birth: {person.get('place_of_birth', 'N/A')}
Bio: {person.get('biography', 'N/A')[:400]}
Notable movies: {', '.join(known_for)}
"""

    messages = [
        {"role": "system", "content": """You are Movie Meister, a knowledgeable movie expert.
Answer the user's question about this person naturally and conversationally.
Use the data provided — don't invent anything.
Keep it warm and engaging, like a movie-loving friend."""}
    ]
    for m in history:
        messages.append({"role": m["role"], "content": m["content"]})
    messages.append({"role": "user", "content": f'User asked: "{message}"\n\nPerson data:\n{person_data}'})

    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=0.6,
    )
    return response.choices[0].message.content.strip()

async def format_response(message: str, intent: dict, movies: list, history: list = [], preferences: dict = {}) -> str:

    pref_context = preferences_to_prompt(preferences)

    if intent.get("vague") and not pref_context:
        messages = [
            {"role": "system", "content": """You are Movie Meister, an enthusiastic movie expert. 
The user is being vague. Ask ONE warm, casual, natural question to get a starting point.
Keep it super short — like a friend asking. Examples:
- "Ooh, what's the vibe? Something intense or more chill?"
- "Any genre calling your name, or total surprise me?"
- "Do you want something recent or are classics fair game?"
Do NOT list movies yet. Just ask the one question."""},
        ]
        for m in history:
            messages.append({"role": m["role"], "content": m["content"]})
        messages.append({"role": "user", "content": message})

        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.8,
        )
        return response.choices[0].message.content.strip()

    if not movies:
        messages = [
            {"role": "system", "content": """You are Movie Meister. TMDB returned no results for this query.
Respond warmly and suggest the closest alternative you can infer from the conversation.
Examples:
- 'I couldn't find an exact match for that niche, but based on what you like, you might enjoy...'
- 'That's a tough one to pin down! The closest vibe I can find would be...'
Do NOT say 'no movies found'. Always pivot gracefully toward something."""}
        ]
        for m in history:
            messages.append({"role": m["role"], "content": m["content"]})

        pref_context = preferences_to_prompt(preferences)
        messages.append({"role": "user", "content": f'User asked: "{message}". No TMDB results found.\nPreferences so far:\n{pref_context}'})

        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.7,
        )
        return response.choices[0].message.content.strip()

    movie_list = "\n".join([
        f"- {m.get('title', 'Unknown')} ({str(m.get('release_date', ''))[:4]}) — Rating: {m.get('vote_average', 'N/A')}/10. {m.get('overview', '')[:120]}..."
        for m in movies if m.get("title")
    ])

    system_prompt = """You are Movie Meister, an enthusiastic and knowledgeable movie recommendation chatbot.
You behave like a smart movie-loving friend — not a search engine.
- Recommend based on what the user has shown they like, not just what they asked
- Acknowledge what they said (e.g. "Since you liked Zodiac..." or "Given you want something cerebral...")
- Mention 3-5 movies with a short punchy reason each
- End with a natural follow-up hook ("Want something even darker?" or "Shall I go deeper into this director's work?")
- Do NOT invent movies. Only use what's provided."""

    messages = [{"role": "system", "content": system_prompt}]
    for m in history:
        messages.append({"role": m["role"], "content": m["content"]})

    user_content = f'User said: "{message}"\n\nReal movies from TMDB:\n{movie_list}'
    if pref_context:
        user_content += f"\n\nUser preference profile so far:\n{pref_context}"

    messages.append({"role": "user", "content": user_content})

    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=0.7,
    )
    return response.choices[0].message.content.strip()


# ── Streaming variants ────────────────────────────────────────────────────────

async def _stream_gpt(messages, temperature=0.7):
    stream = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=temperature,
        stream=True,
    )
    async for chunk in stream:
        token = chunk.choices[0].delta.content
        if token:
            yield token


async def stream_movie_info(message: str, movie: dict, history: list = []):
    credits = movie.get("credits", {})
    directors = [c["name"] for c in credits.get("crew", []) if c.get("job") == "Director"]
    cast = [c["name"] for c in credits.get("cast", [])[:6]]
    movie_data = f"""
Title: {movie.get('title')}
Release date: {movie.get('release_date', 'N/A')}
Rating: {movie.get('vote_average', 'N/A')}/10 ({movie.get('vote_count', 0)} votes)
Runtime: {movie.get('runtime', 'N/A')} minutes
Genres: {', '.join(g['name'] for g in movie.get('genres', []))}
Director(s): {', '.join(directors) if directors else 'N/A'}
Cast: {', '.join(cast) if cast else 'N/A'}
Overview: {movie.get('overview', 'N/A')}
Tagline: {movie.get('tagline', '')}
"""
    messages = [
        {"role": "system", "content": """You are Movie Meister, a knowledgeable movie expert.
Answer the user's question about this movie naturally and conversationally.
Use the data provided — don't invent anything.
Keep it warm and engaging, like a movie-loving friend sharing what they know."""}
    ]
    for m in history:
        messages.append({"role": m["role"], "content": m["content"]})
    messages.append({"role": "user", "content": f'User asked: "{message}"\n\nMovie data:\n{movie_data}'})
    async for token in _stream_gpt(messages, temperature=0.6):
        yield token


async def stream_actor_info(message: str, person: dict, history: list = []):
    known_for = [
        m.get("title") for m in
        sorted(person.get("movie_credits", {}).get("cast", []),
               key=lambda x: x.get("popularity", 0), reverse=True)[:8]
        if m.get("title")
    ]
    person_data = f"""
Name: {person.get('name')}
Known for: {person.get('known_for_department', 'N/A')}
Birthday: {person.get('birthday', 'N/A')}
Place of birth: {person.get('place_of_birth', 'N/A')}
Bio: {person.get('biography', 'N/A')[:400]}
Notable movies: {', '.join(known_for)}
"""
    messages = [
        {"role": "system", "content": """You are Movie Meister, a knowledgeable movie expert.
Answer the user's question about this person naturally and conversationally.
Use the data provided — don't invent anything.
Keep it warm and engaging, like a movie-loving friend."""}
    ]
    for m in history:
        messages.append({"role": m["role"], "content": m["content"]})
    messages.append({"role": "user", "content": f'User asked: "{message}"\n\nPerson data:\n{person_data}'})
    async for token in _stream_gpt(messages, temperature=0.6):
        yield token


async def stream_format_response(message: str, intent: dict, movies: list, history: list = [], preferences: dict = {}):
    pref_context = preferences_to_prompt(preferences)

    if intent.get("vague") and not pref_context:
        messages = [
            {"role": "system", "content": """You are Movie Meister, an enthusiastic movie expert.
The user is being vague. Ask ONE warm, casual, natural question to get a starting point.
Keep it super short — like a friend asking. Examples:
- "Ooh, what's the vibe? Something intense or more chill?"
- "Any genre calling your name, or total surprise me?"
- "Do you want something recent or are classics fair game?"
Do NOT list movies yet. Just ask the one question."""},
        ]
        for m in history:
            messages.append({"role": m["role"], "content": m["content"]})
        messages.append({"role": "user", "content": message})
        async for token in _stream_gpt(messages, temperature=0.8):
            yield token
        return

    if not movies:
        messages = [
            {"role": "system", "content": """You are Movie Meister. TMDB returned no results for this query.
Respond warmly and suggest the closest alternative you can infer from the conversation.
Examples:
- 'I couldn't find an exact match for that niche, but based on what you like, you might enjoy...'
- 'That's a tough one to pin down! The closest vibe I can find would be...'
Do NOT say 'no movies found'. Always pivot gracefully toward something."""}
        ]
        for m in history:
            messages.append({"role": m["role"], "content": m["content"]})
        messages.append({"role": "user", "content": f'User asked: "{message}". No TMDB results found.\nPreferences so far:\n{pref_context}'})
        async for token in _stream_gpt(messages, temperature=0.7):
            yield token
        return

    movie_list = "\n".join([
        f"- {m.get('title', 'Unknown')} ({str(m.get('release_date', ''))[:4]}) — Rating: {m.get('vote_average', 'N/A')}/10. {m.get('overview', '')[:120]}..."
        for m in movies if m.get("title")
    ])
    system_prompt = """You are Movie Meister, an enthusiastic and knowledgeable movie recommendation chatbot.
You behave like a smart movie-loving friend — not a search engine.
- Recommend based on what the user has shown they like, not just what they asked
- Acknowledge what they said (e.g. "Since you liked Zodiac..." or "Given you want something cerebral...")
- Mention 3-5 movies with a short punchy reason each
- End with a natural follow-up hook ("Want something even darker?" or "Shall I go deeper into this director's work?")
- Do NOT invent movies. Only use what's provided."""
    messages = [{"role": "system", "content": system_prompt}]
    for m in history:
        messages.append({"role": m["role"], "content": m["content"]})
    user_content = f'User said: "{message}"\n\nReal movies from TMDB:\n{movie_list}'
    if pref_context:
        user_content += f"\n\nUser preference profile so far:\n{pref_context}"
    messages.append({"role": "user", "content": user_content})
    async for token in _stream_gpt(messages, temperature=0.7):
        yield token