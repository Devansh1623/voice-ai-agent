"""MongoDB: transcripts, extracted JSON and decision logs. Their shape changes from call to call."""
from datetime import datetime, timezone
from functools import lru_cache

from pymongo import MongoClient

from app.config import MONGO_DB, MONGO_URL


@lru_cache
def db():
    return MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000)[MONGO_DB]


def reset():
    """Clear only this demo's own collections."""
    for name in ("transcripts", "extractions", "decisions"):
        db()[name].delete_many({})


def save(collection: str, document: dict):
    db()[collection].insert_one({**document, "created_at": datetime.now(timezone.utc)})


def human_cases() -> list[dict]:
    return list(db().decisions.find({"sent_to_human": True}, {"_id": 0}).sort([("urgent", -1), ("created_at", 1)]))
