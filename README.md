# 🎬 Movie Meister

A focused movie recommendation chatbot that only talks about movies. Built with React, FastAPI, OpenAI, and TMDB — demonstrating real chatbot architecture, API orchestration, and conversational UX design.

> **Internship project** — not a general AI assistant. Movie Meister is a specialized, stateful chatbot that recommends movies, answers questions about films and actors, and learns your taste through conversation.

---

## What it does

- Recommends movies based on mood, genre, vibe, or similar titles
- Answers questions about specific movies (cast, director, rating, runtime)
- Answers questions about actors and directors (bio, notable films)
- Learns your preferences over the course of a conversation
- Avoids repeating suggestions you've already seen or rejected
- Politely refuses non-movie questions and stays in character
- Streams responses token by token for a natural conversational feel

---

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React (Create React App) |
| Backend | Python FastAPI |
| Language model | OpenAI gpt-4o-mini |
| Movie data | TMDB API (free developer tier) |
| Streaming | Server-Sent Events (SSE) |
| Logging | JSON file logging |

---

## Architecture

```mermaid
flowchart TD
    A["React chat UI\nmessage + history[ ] + preferences{ }"] -->|POST /chat| B["FastAPI /chat\norchestrates + streams SSE"]
    B --> C["OpenAI call 1\nintent extractor"]
    C -->|off_topic| D["Topic guard\npolite redirect"]
    C --> E["TMDB API\nmovies, credits, people"]
    C --> F["Preference manager\nupdate + resolve conflicts"]
    E --> G["OpenAI call 2\nresponse formatter"]
    F --> G
    G -->|SSE tokens| H["React chat UI\nstreamed reply"]
    G -.->|logs| I["JSON logger\nchat_logs.json"]
```

**Key principle:** OpenAI handles language only. TMDB provides all factual movie data. GPT never invents a movie title, rating, or cast member.

Every request = **2 OpenAI calls** + **0 or 1 TMDB calls**.

---

## How it works

Every message follows this flow:

1. React sends `{ message, history[], preferences{} }` to `POST /chat`
2. FastAPI calls OpenAI to extract structured intent — genre, mood, query type, preference updates
3. If off-topic → short circuits immediately, returns polite redirect, zero more API calls
4. Preference manager updates the evolving taste profile
5. Routes by `query_type`:
   - `recommendation` → TMDB fetch → OpenAI format
   - `movie_info` → TMDB movie details → OpenAI format
   - `actor_info` → TMDB person details → OpenAI format
   - `vague` (no preferences yet) → OpenAI asks one soft question, no TMDB call
6. Response streams back token by token via SSE
7. Everything logged to `chat_logs.json`

---

## Preference system

The bot builds a preference profile silently over the course of the conversation:

```json
{
  "liked_movies": ["Interstellar"],
  "disliked_movies": [],
  "liked_genres": ["sci-fi"],
  "disliked_genres": [],
  "mood_signals": ["emotional", "psychological"],
  "currently_avoiding": ["dark"],
  "recommended_movies": ["Arrival", "Gravity", "Ex Machina"],
  "rejected_movies": ["Blade Runner 2049"]
}
```

- Newer signals override older contradictions — "I liked dark movies" → later "nothing dark now" → handled cleanly
- `recommended_movies` grows every turn so the bot never repeats suggestions
- `currently_avoiding` is separate from permanent dislikes — mood-based and reversible
- Preferences reset on page refresh (session-only, no database needed)

---

## Project structure

```
movie-meister/
├── backend/
│   ├── main.py                   # FastAPI app, routing, streaming
│   ├── .env                      # API keys (not committed)
│   └── services/
│       ├── intent_extractor.py   # OpenAI call 1 — structured intent + preference updates
│       ├── tmdb_service.py       # TMDB API — movies, credits, people
│       ├── response_formatter.py # OpenAI call 2 — streaming natural language reply
│       ├── preference_manager.py # Preference conflict resolution + prompt formatting
│       └── logger.py             # JSON turn-by-turn logging
└── frontend/
    └── src/
        ├── App.js                # Chat UI, streaming reader, state management
        └── App.css               # Styling
```

---

## Getting started

### Prerequisites
- Python 3.10+
- Node.js 18+
- An [OpenAI API key](https://platform.openai.com)
- A [TMDB API key](https://www.themoviedb.org/settings/api) (free developer tier)

### 1. Clone the repo

```bash
git clone https://github.com/Heeya13/MovieMiester.git
cd MovieMiester
```

### 2. Set up the backend

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# Mac/Linux
source venv/bin/activate

pip install fastapi uvicorn openai httpx python-dotenv
```

Create a `.env` file inside the `backend` folder:

```
OPENAI_API_KEY=your_openai_key_here
TMDB_API_KEY=your_tmdb_key_here
```

Start the backend:

```bash
uvicorn main:app --reload
```

Backend runs at `http://127.0.0.1:8000`

### 3. Set up the frontend

```bash
cd ../frontend
npm install
npm start
```

Frontend runs at `http://localhost:3000`

### 4. Open the app

Go to `http://localhost:3000` and start chatting!

---

## Example conversation

| Turn | User | What happens under the hood |
|---|---|---|
| 1 | "recommend something" | Detected as vague → asks one soft question, no TMDB call |
| 2 | "something dark and psychological" | genre=thriller, mood=psychological → TMDB discover → streamed reply |
| 3 | "i didn't like Prisoners" | Prisoners added to rejected_movies, removed from future suggestions |
| 4 | "who directed Zodiac?" | query_type=movie_info → TMDB /movie/{id}+credits → director, cast, rating |
| 5 | "actually something feel-good now" | "dark" moves to currently_avoiding, "feel-good" added to mood_signals |
| 6 | "what's 2+2" | off_topic=true → zero API calls → polite redirect |

---

## Logging

Every turn is logged to `backend/chat_logs.json`:

```json
{
  "timestamp": "2026-05-22T14:32:01",
  "duration_ms": 1823,
  "off_topic": false,
  "conversation_turn": 3,
  "conversation_history": [],
  "user_message": "movies like Interstellar",
  "extracted_intent": {},
  "tmdb_results_count": 8,
  "tmdb_results": [],
  "final_reply": "Since you loved Interstellar..."
}
```

---

## Environment variables

| Variable | Description |
|---|---|
| `OPENAI_API_KEY` | Your OpenAI API key |
| `TMDB_API_KEY` | Your TMDB v3 API key |

Never commit your `.env` file — it's included in `.gitignore`.

---

## Built by

Heeya — internship learning project exploring chatbot architecture, prompt engineering, and API orchestration.
