"""
Persistent JSON-based Database for SkillSwap
==============================================
This module provides a fully async-compatible, file-backed database
that behaves identically to the Motor/MongoDB interface used in the rest
of the app.  All data is persisted to `skillswap_data.json` in the
backend directory, so nothing is lost between server restarts.

No MongoDB installation is required.
"""

import json
import os
import asyncio
from bson import ObjectId
from datetime import datetime

# Path where data will be saved
DATA_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "skillswap_data.json")


def _serialize(obj):
    """Convert ObjectId / datetime to JSON-safe types."""
    if isinstance(obj, ObjectId):
        return str(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")


def _load_data() -> dict:
    """Load the JSON store from disk, or return empty structure."""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                pass
    return {"users": [], "quests": [], "skills": [], "reviews": []}


def _save_data(data: dict):
    """Write the full data store back to disk."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=_serialize)


# ── Cursor helpers ────────────────────────────────────────────────────────────

class _Cursor:
    def __init__(self, data):
        self._data = list(data)

    def skip(self, n):
        return _Cursor(self._data[n:])

    def limit(self, n):
        return _Cursor(self._data[:n] if n else self._data)

    def sort(self, sort_args):
        d = list(self._data)
        for key, direction in reversed(sort_args):
            d.sort(key=lambda x: x.get(key, 0) or 0, reverse=(direction == -1))
        return _Cursor(d)

    async def to_list(self, length=None):
        if length:
            return self._data[:length]
        return self._data


class _InsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


# ── Collection ────────────────────────────────────────────────────────────────

class _Collection:
    def __init__(self, name: str):
        self._name = name

    def _read(self):
        return _load_data().get(self._name, [])

    def _write(self, docs):
        data = _load_data()
        data[self._name] = docs
        _save_data(data)

    def _match(self, doc: dict, query: dict) -> bool:
        for k, v in query.items():
            doc_val = doc.get(k)
            if isinstance(v, dict):
                if "$ne" in v:
                    cmp = v["$ne"]
                    if isinstance(cmp, ObjectId):
                        cmp = str(cmp)
                    if isinstance(doc_val, ObjectId):
                        doc_val = str(doc_val)
                    if doc_val == cmp:
                        return False
                elif "$in" in v:
                    haystack = v["$in"]
                    # doc_val may be a list (embedded array field) or scalar
                    # Support dotted paths like "skills_teach.skill_name"
                    if "." in k:
                        return False  # handled via aggregate
                    if not isinstance(doc_val, list):
                        doc_val = [doc_val]
                    if not any(item in haystack for item in doc_val):
                        return False
                else:
                    return False
            else:
                # Normalise ObjectId comparisons
                if isinstance(v, ObjectId):
                    v = str(v)
                if isinstance(doc_val, ObjectId):
                    doc_val = str(doc_val)
                if doc_val != v:
                    return False
        return True

    async def find_one(self, query: dict):
        for doc in self._read():
            if self._match(doc, query):
                return dict(doc)
        return None

    async def insert_one(self, document: dict):
        docs = self._read()
        doc = dict(document)
        if "_id" not in doc:
            doc["_id"] = str(ObjectId())
        elif isinstance(doc["_id"], ObjectId):
            doc["_id"] = str(doc["_id"])
        docs.append(doc)
        self._write(docs)
        return _InsertResult(doc["_id"])

    async def update_one(self, query: dict, update: dict):
        docs = self._read()
        for doc in docs:
            if self._match(doc, query):
                if "$set" in update:
                    for k, v in update["$set"].items():
                        if isinstance(v, ObjectId):
                            v = str(v)
                        doc[k] = v
                break
        self._write(docs)

    def find(self, query=None):
        docs = self._read()
        if not query:
            return _Cursor(docs)
        return _Cursor([dict(d) for d in docs if self._match(d, query)])

    def aggregate(self, pipeline):
        """Minimal aggregate support for the skill-matching query."""
        docs = self._read()
        match_stage = pipeline[0].get("$match", {}) if pipeline else {}

        # Extract the $ne id and $in skill lists
        id_ne = match_stage.get("_id", {}).get("$ne")
        if isinstance(id_ne, ObjectId):
            id_ne = str(id_ne)

        teach_in = match_stage.get("skills_teach.skill_name", {}).get("$in", [])
        learn_in = match_stage.get("skills_learn.skill_name", {}).get("$in", [])

        results = []
        for doc in docs:
            doc_id = str(doc.get("_id", ""))
            if id_ne and doc_id == id_ne:
                continue
            doc_teaches = [s["skill_name"] for s in doc.get("skills_teach", [])]
            doc_learns  = [s["skill_name"] for s in doc.get("skills_learn",  [])]

            teach_ok = any(s in teach_in for s in doc_teaches) if teach_in else True
            learn_ok = any(s in learn_in for s in doc_learns)  if learn_in else True

            if teach_ok and learn_ok:
                results.append(dict(doc))

        return _Cursor(results)

    async def create_index(self, *args, **kwargs):
        """No-op — indexes are not needed for the JSON store."""
        pass

    async def drop(self):
        data = _load_data()
        data[self._name] = []
        _save_data(data)


# ── Database façade ───────────────────────────────────────────────────────────

class _Database:
    def __init__(self):
        self.users   = _Collection("users")
        self.quests  = _Collection("quests")
        self.skills  = _Collection("skills")
        self.reviews = _Collection("reviews")


_db = _Database()


# ── Public API (matches the Motor interface used by main.py) ──────────────────

async def connect_to_mongo():
    os.makedirs(os.path.dirname(DATA_FILE) if os.path.dirname(DATA_FILE) else ".", exist_ok=True)
    print(f"[OK] Using persistent JSON database: {DATA_FILE}")


async def close_mongo_connection():
    print("[OK] JSON database session closed.")


def get_database():
    return _db
