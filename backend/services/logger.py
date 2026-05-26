import json
import os
from datetime import datetime

LOG_FILE = "chat_logs.json"

def load_logs():
    if not os.path.exists(LOG_FILE):
        return []
    with open(LOG_FILE, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []

def save_log(entry: dict):
    logs = load_logs()
    logs.append(entry)
    with open(LOG_FILE, "w") as f:
        json.dump(logs, f, indent=2)

def log_conversation(
    user_message: str,
    history: list,
    extracted_intent: dict,
    tmdb_results: list,
    final_reply: str,
    duration_ms: float,
    off_topic: bool = False
):
    entry = {
        "timestamp": datetime.now().isoformat(),
        "duration_ms": round(duration_ms, 2),
        "off_topic": off_topic,
        "conversation_turn": len(history) + 1,
        "conversation_history": [
            {"role": m["role"], "content": m["content"]}
            for m in history
        ],
        "user_message": user_message,
        "extracted_intent": extracted_intent,
        "tmdb_results_count": len(tmdb_results),
        "tmdb_results": [
            {
                "title": m.get("title"),
                "release_date": m.get("release_date"),
                "rating": m.get("vote_average"),
                "overview": m.get("overview", "")[:200],
            }
            for m in tmdb_results if m.get("title")
        ],
        "final_reply": final_reply,
    }
    save_log(entry)
    print(f"[LOG] {entry['timestamp']} | turn={entry['conversation_turn']} | {round(duration_ms)}ms | off_topic={off_topic} | \"{user_message[:50]}\"")