def update_preferences(current: dict, updates: dict) -> dict:
    prefs = {
        "liked_movies": current.get("liked_movies", []),
        "disliked_movies": current.get("disliked_movies", []),
        "liked_genres": current.get("liked_genres", []),
        "disliked_genres": current.get("disliked_genres", []),
        "mood_signals": current.get("mood_signals", []),
        "currently_avoiding": current.get("currently_avoiding", []),
        "recommended_movies": current.get("recommended_movies", []),  # ADD
        "rejected_movies": current.get("rejected_movies", []),        # ADD
    }
    
    # Add new liked genres
    for item in updates.get("liked_genres", []):
        if item:
            # If they previously said they disliked/avoided it, remove that
            prefs["disliked_genres"] = [x for x in prefs["disliked_genres"] if x.lower() != item.lower()]
            prefs["currently_avoiding"] = [x for x in prefs["currently_avoiding"] if x.lower() != item.lower()]
            if item not in prefs["liked_genres"]:
                prefs["liked_genres"].append(item)

    # Add new disliked genres — also move OUT of liked
    for item in updates.get("disliked_genres", []):
        if item:
            prefs["liked_genres"] = [x for x in prefs["liked_genres"] if x.lower() != item.lower()]
            prefs["currently_avoiding"] = [x for x in prefs["currently_avoiding"] if x.lower() != item.lower()]
            if item not in prefs["disliked_genres"]:
                prefs["disliked_genres"].append(item)

    # Handle mood signals — newer overrides older contradictions
    for item in updates.get("mood_signals", []):
        if item:
            # Check if a contradicting signal exists (e.g. "not dark" overrides "dark")
            opposite = get_opposite(item)
            if opposite:
                prefs["mood_signals"] = [x for x in prefs["mood_signals"] if x.lower() != opposite.lower()]
                prefs["currently_avoiding"] = [x for x in prefs["currently_avoiding"] if x.lower() != opposite.lower()]
                if item.startswith("not ") or item.startswith("no "):
                    clean = item.replace("not ", "").replace("no ", "").strip()
                    prefs["mood_signals"] = [x for x in prefs["mood_signals"] if x.lower() != clean.lower()]
                    if clean not in prefs["currently_avoiding"]:
                        prefs["currently_avoiding"].append(clean)
                else:
                    if item not in prefs["mood_signals"]:
                        prefs["mood_signals"].append(item)
            else:
                if item not in prefs["mood_signals"]:
                    prefs["mood_signals"].append(item)

    # Standard additions for movies
    for item in updates.get("liked_movies", []):
        if item and item not in prefs["liked_movies"]:
            prefs["disliked_movies"] = [x for x in prefs["disliked_movies"] if x.lower() != item.lower()]
            prefs["liked_movies"].append(item)

    for item in updates.get("disliked_movies", []):
        if item and item not in prefs["disliked_movies"]:
            prefs["liked_movies"] = [x for x in prefs["liked_movies"] if x.lower() != item.lower()]
            prefs["disliked_movies"].append(item)

    for item in updates.get("rejected_movies", []):
        if item and item not in prefs["rejected_movies"]:
            prefs["recommended_movies"] = [x for x in prefs["recommended_movies"] if x.lower() != item.lower()]
            prefs["rejected_movies"].append(item)

    return prefs


def get_opposite(signal: str) -> str | None:
    opposites = {
        "dark": "feel-good", "feel-good": "dark",
        "light": "heavy", "heavy": "light",
        "fast-paced": "slow-paced", "slow-paced": "fast-paced",
        "cerebral": "action-heavy", "action-heavy": "cerebral",
        "emotional": "detached", "detached": "emotional",
        "serious": "funny", "funny": "serious",
        "violent": "non-violent", "non-violent": "violent",
    }
    return opposites.get(signal.lower())


def preferences_to_prompt(prefs: dict) -> str:
    if not any(prefs.values()):
        return ""

    parts = []
    if prefs.get("liked_movies"):
        parts.append(f"Liked movies: {', '.join(prefs['liked_movies'])}")
    if prefs.get("disliked_movies"):
        parts.append(f"Already seen or disliked: {', '.join(prefs['disliked_movies'])}")
    if prefs.get("liked_genres"):
        parts.append(f"Preferred genres: {', '.join(prefs['liked_genres'])}")
    if prefs.get("disliked_genres"):
        parts.append(f"Dislikes: {', '.join(prefs['disliked_genres'])}")
    if prefs.get("mood_signals"):
        parts.append(f"Preferred mood/tone: {', '.join(prefs['mood_signals'])}")
    if prefs.get("currently_avoiding"):
        parts.append(f"Currently NOT in the mood for: {', '.join(prefs['currently_avoiding'])}")
    if prefs.get("recommended_movies"):
        parts.append(f"Already suggested to user — do NOT repeat: {', '.join(prefs['recommended_movies'])}")
    if prefs.get("rejected_movies"):
        parts.append(f"User rejected these — never suggest again: {', '.join(prefs['rejected_movies'])}")

    return "\n".join(parts)