# Live GitHub data for the card endpoint (api/card.py).
# Fresh numbers are kept in memory for TTL seconds; if GitHub can't be read, the saved state.json is used instead.
import json, os, time
from datetime import datetime, timezone

import fetch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TTL = 600

_cache = {"at": 0.0, "state": None}


def reset_cache():
    _cache.update(at=0.0, state=None)


def profile():
    with open(os.path.join(ROOT, "profile.json"), encoding="utf8") as f:
        return json.load(f)


def saved_state():
    with open(os.path.join(HERE, "state.json"), encoding="utf8") as f:
        return json.load(f)


def load_state(now=None, collect=fetch.collect):
    now = time.time() if now is None else now
    if _cache["state"] is not None and now - _cache["at"] < TTL:
        return _cache["state"]
    saved = saved_state()
    try:
        state, errors = collect(profile(), datetime.now(timezone.utc).date(), saved)
        state = dict(state, live=not errors)
    except Exception:
        state = saved
    _cache.update(at=now, state=state)
    return state


# ------------------------------------------------------------------ card endpoint
CARDS = ("github", "heatmap", "weekly", "whoami", "project")
THEME_NAMES = ("light", "dark")
CACHE = "public, max-age=1800, s-maxage=1800, stale-while-revalidate=86400"


def _plain(status, text):
    return status, {"Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store"}, text


def respond(query, state=None):
    """query: {name: value} from the URL. Returns (status, headers, body)."""
    import cards
    from kit import THEMES

    card = query.get("card", "")
    theme = query.get("theme", "light")
    phone = query.get("phone", "0") in ("1", "true")
    if card not in CARDS:
        return _plain(400, f"card must be one of: {', '.join(CARDS)}")
    if theme not in THEME_NAMES:
        return _plain(400, "theme must be light or dark")
    P = profile()
    S = load_state() if state is None else state
    today = datetime.now(timezone.utc).date()
    t = THEMES[theme]
    if card == "project":
        p = next((p for p in P["projects"] if p["id"] == query.get("id")), None)
        if p is None:
            return _plain(404, "no project with that id")
        svg = cards.project(t, p, S, today, phone)
    elif card == "github":
        svg = cards.stats(t, P, S, today, phone)
    else:
        svg = getattr(cards, card)(t, P, S, today, phone)
    return 200, {"Content-Type": "image/svg+xml; charset=utf-8", "Cache-Control": CACHE}, svg
