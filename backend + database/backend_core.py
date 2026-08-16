"""
SkillSwap — backend_core.py
============================
File 1 of 2 : Infrastructure, Database, Models, Services and App Setup
Run with    : uvicorn backend_core:app --reload --port 8000
"""

# ── Top-level imports ────────────────────────────────────────────────────
import os
import json
import asyncio
from datetime import datetime, timedelta
from typing import Optional, List, Any, Tuple

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings
from bson import ObjectId
from jose import jwt
import bcrypt
from google import genai


# ════════════════════════════════════════════════════════════
#  1. CONFIGURATION
# ════════════════════════════════════════════════════════════
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    ENVIRONMENT: str = "development"
    PORT: int = 8000
    
    # MongoDB Config
    MONGODB_URI: str = "mongodb://localhost:27017" # Default local fallback
    DATABASE_NAME: str = "skillswap_db"
    
    # Security
    SECRET_KEY: str = "super-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    
    # Gemini AI
    GEMINI_API_KEY: str = ""
    
    class Config:
        env_file = ".env"

settings = Settings()



# ════════════════════════════════════════════════════════════
#  2. SECURITY  (password hashing + JWT tokens)
# ════════════════════════════════════════════════════════════
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
import bcrypt
from fastapi.security import OAuth2PasswordBearer


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt



# ════════════════════════════════════════════════════════════
#  3. JSON DATABASE ENGINE  (replaces MongoDB — no install needed)
# ════════════════════════════════════════════════════════════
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



# ════════════════════════════════════════════════════════════
#  4. DATA MODELS
# ════════════════════════════════════════════════════════════

# ── User models ──────────────────────────────────────────────
from typing import Optional, List
from pydantic import BaseModel, Field

class PyObjectId(str):
    @classmethod
    def __get_pydantic_core_schema__(cls, _source_type, _handler):
        from pydantic_core import core_schema
        return core_schema.str_schema()

class SkillItem(BaseModel):
    skill_name: str
    level: int

class AvailabilitySlot(BaseModel):
    day: str
    start_time: str
    end_time: str

class UserBase(BaseModel):
    name: str
    email: str
    department: Optional[str] = None
    year: Optional[int] = None
    bio: Optional[str] = None
    avatar: Optional[str] = None
    skills_teach: List[SkillItem] = []
    skills_learn: List[SkillItem] = []
    availability: List[AvailabilitySlot] = []

class UserCreate(UserBase):
    password: str

class UserUpdate(BaseModel):
    name: Optional[str] = None
    department: Optional[str] = None
    year: Optional[int] = None
    bio: Optional[str] = None
    avatar: Optional[str] = None
    skills_teach: Optional[List[SkillItem]] = None
    skills_learn: Optional[List[SkillItem]] = None
    availability: Optional[List[AvailabilitySlot]] = None

class UserInDB(UserBase):
    id: Optional[PyObjectId] = Field(alias="_id", default=None)
    password_hash: str
    xp: int = 0
    coins: int = 0
    level: int = 1
    level_title: str = "Rookie"
    reputation: float = 0.0
    rating: float = 0.0
    review_count: int = 0
    badges: List[str] = []

class UserResponse(UserBase):
    id: Optional[PyObjectId] = Field(alias="_id", default=None)
    xp: int
    coins: int
    level: int
    level_title: str
    reputation: float
    rating: float
    review_count: int
    badges: List[str]

    class Config:
        populate_by_name = True


# ── Quest models ──────────────────────────────────────────────
from typing import Optional, List
from pydantic import BaseModel, Field

class QuestBase(BaseModel):
    initiator_id: PyObjectId
    receiver_id: PyObjectId
    initiator_teaches: str
    receiver_teaches: str
    status: str = "PENDING"
    time_slots: List[str] = []
    session_notes: Optional[str] = None

class QuestCreate(BaseModel):
    receiver_id: str
    initiator_teaches: str
    receiver_teaches: str
    time_slots: List[str]
    session_notes: Optional[str] = None

class QuestInDB(QuestBase):
    id: Optional[PyObjectId] = Field(alias="_id", default=None)

class QuestResponse(QuestInDB):
    class Config:
        populate_by_name = True


# ── Review models ─────────────────────────────────────────────
from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime

class ReviewBase(BaseModel):
    quest_id: Optional[str] = None
    reviewer_id: Optional[str] = None
    reviewed_id: str
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = ""
    skill_name: Optional[str] = ""
    created_at: Optional[str] = None

class ReviewCreate(BaseModel):
    quest_id: Optional[str] = None
    reviewed_id: str
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = ""
    skill_name: Optional[str] = ""

class ReviewInDB(ReviewBase):
    id: Optional[PyObjectId] = Field(alias="_id", default=None)

class ReviewResponse(ReviewBase):
    id: Optional[PyObjectId] = Field(alias="_id", default=None)
    reviewer_name: Optional[str] = None
    reviewed_name: Optional[str] = None

    class Config:
        populate_by_name = True



# ════════════════════════════════════════════════════════════
#  5. GAMIFICATION SERVICE
# ════════════════════════════════════════════════════════════
from bson import ObjectId

# Level mapping
# 1: Rookie
# 2: Novice
# 3: Apprentice
# 4: Adept
# 5: Expert
# 6: Master
# 7: Grandmaster
# 8: Legend

def calculate_level(xp: int) -> tuple[int, str]:
    if xp >= 5000:
        return 8, "Legend"
    elif xp >= 3000:
        return 7, "Grandmaster"
    elif xp >= 1500:
        return 6, "Master"
    elif xp >= 800:
        return 5, "Expert"
    elif xp >= 400:
        return 4, "Adept"
    elif xp >= 200:
        return 3, "Apprentice"
    elif xp >= 50:
        return 2, "Novice"
    else:
        return 1, "Rookie"

async def award_completion_rewards(initiator_id: str, receiver_id: str):
    db = get_database()
    
    xp_reward = 150
    coins_reward = 50
    
    for user_id in [initiator_id, receiver_id]:
        user = await db.users.find_one({"_id": user_id})
        if not user and ObjectId.is_valid(user_id):
            user = await db.users.find_one({"_id": ObjectId(user_id)})
            
        if user:
            new_xp = user.get("xp", 0) + xp_reward
            new_coins = user.get("coins", 0) + coins_reward
            new_level, new_title = calculate_level(new_xp)
            
            badges = user.get("badges", [])
            if "First Quest" not in badges:
                badges.append("First Quest")
                
            await db.users.update_one(
                {"_id": user_id},
                {"$set": {
                    "xp": new_xp,
                    "coins": new_coins,
                    "level": new_level,
                    "level_title": new_title,
                    "badges": badges
                }}
            )
            if ObjectId.is_valid(user_id):
                await db.users.update_one(
                    {"_id": ObjectId(user_id)},
                    {"$set": {
                        "xp": new_xp,
                        "coins": new_coins,
                        "level": new_level,
                        "level_title": new_title,
                        "badges": badges
                    }}
                )



# ════════════════════════════════════════════════════════════
#  6. GEMINI AI AGENT
# ════════════════════════════════════════════════════════════
import json
from google import genai

def get_gemini_client():
    if not settings.GEMINI_API_KEY or settings.GEMINI_API_KEY == "your_google_gemini_api_key_here":
        return None
    try:
        return genai.Client(api_key=settings.GEMINI_API_KEY)
    except:
        return None

DAY_ALIASES = {
    "mon": "Mon", "monday": "Mon",
    "tue": "Tue", "tues": "Tue", "tuesday": "Tue",
    "wed": "Wed", "wednesday": "Wed",
    "thu": "Thu", "thur": "Thu", "thurs": "Thu", "thursday": "Thu",
    "fri": "Fri", "friday": "Fri",
    "sat": "Sat", "saturday": "Sat",
    "sun": "Sun", "sunday": "Sun"
}

def parse_days(day_str: str):
    if not day_str:
        return []
    raw = [d.strip().lower() for d in day_str.replace("/", ",").replace("&", ",").split(",") if d.strip()]
    canonical = []
    for t in raw:
        if t in DAY_ALIASES:
            canonical.append(DAY_ALIASES[t])
        else:
            for k, v in DAY_ALIASES.items():
                if t.startswith(k):
                    canonical.append(v)
                    break
    return list(dict.fromkeys(canonical))

DAY_ORDER = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

def get_day_schedules(slots):
    day_map = {}
    for s in slots:
        days = parse_days(s.get("day", ""))
        st_str = s.get("start_time", "00:00")
        et_str = s.get("end_time", "23:59")
        try:
            st_min = int(st_str.split(":")[0]) * 60 + int(st_str.split(":")[1])
            et_min = int(et_str.split(":")[0]) * 60 + int(et_str.split(":")[1])
        except:
            st_min = 0
            et_min = 1439
            
        for d in days:
            if d not in day_map:
                day_map[d] = []
            day_map[d].append((st_min, et_min, st_str, et_str))
    return day_map

def calculate_schedule_overlap(slots_a, slots_b):
    day_map_a = get_day_schedules(slots_a)
    day_map_b = get_day_schedules(slots_b)
    
    mutual_sync_days = []
    shared_diff_hours_days = []
    
    for day in DAY_ORDER:
        if day in day_map_a and day in day_map_b:
            has_overlap = False
            overlap_win = ""
            for (st_a, et_a, st_a_str, et_a_str) in day_map_a[day]:
                for (st_b, et_b, st_b_str, et_b_str) in day_map_b[day]:
                    s_max = max(st_a, st_b)
                    e_min = min(et_a, et_b)
                    if s_max < e_min:
                        has_overlap = True
                        s_max_str = f"{s_max // 60:02d}:{s_max % 60:02d}"
                        e_min_str = f"{e_min // 60:02d}:{e_min % 60:02d}"
                        overlap_win = f"({s_max_str} - {e_min_str})"
                        break
                if has_overlap:
                    break
            
            if has_overlap:
                mutual_sync_days.append(f"{day} {overlap_win}")
            else:
                a_str = f"{day_map_a[day][0][2]}-{day_map_a[day][0][3]}"
                b_str = f"{day_map_b[day][0][2]}-{day_map_b[day][0][3]}"
                shared_diff_hours_days.append(f"{day} (You: {a_str} vs Peer: {b_str})")
                
    return mutual_sync_days, shared_diff_hours_days

async def generate_skillswap_match_explanation(user_a: dict, user_b: dict) -> str:
    client = get_gemini_client()
    user_a_learn = [s.get('skill_name', '') for s in user_a.get('skills_learn', []) if s.get('skill_name')]
    user_a_teach = [s.get('skill_name', '') for s in user_a.get('skills_teach', []) if s.get('skill_name')]
    user_b_teach = [s.get('skill_name', '') for s in user_b.get('skills_teach', []) if s.get('skill_name')]
    user_b_learn = [s.get('skill_name', '') for s in user_b.get('skills_learn', []) if s.get('skill_name')]
    
    can_learn = [s for s in user_b_teach if any(l.lower() in s.lower() or s.lower() in l.lower() for l in user_a_learn)]
    can_teach = [s for s in user_a_teach if any(l.lower() in s.lower() or s.lower() in l.lower() for l in user_b_learn)]
    
    slots_a = user_a.get("availability", [])
    slots_b = user_b.get("availability", [])
    
    avail_a_str = ", ".join([f"{s.get('day')} ({s.get('start_time')}-{s.get('end_time')})" for s in slots_a if s.get('day')]) or "Flexible Schedule"
    avail_b_str = ", ".join([f"{s.get('day')} ({s.get('start_time')}-{s.get('end_time')})" for s in slots_b if s.get('day')]) or "Flexible Schedule"
    
    learn_str = ", ".join(can_learn) if can_learn else ""
    teach_str = ", ".join(can_teach) if can_teach else ""

    exact_overlaps, different_hours = calculate_schedule_overlap(slots_a, slots_b)
    num_sync = len(exact_overlaps)

    if not client:
        if num_sync >= 1:
            days_label = ", ".join([d.split(" ")[0] for d in exact_overlaps])
            time_win = exact_overlaps[0].split(" ", 1)[1] if " " in exact_overlaps[0] else ""
            if can_learn and can_teach:
                return f"AI SkillSync: Excellent 2-Way Synchronous Match ({days_label} {time_win})! {user_b.get('name')} teaches {learn_str} and wants to learn {teach_str}."
            elif can_learn:
                return f"AI SkillSync: 1-Way Synchronous Mentorship ({days_label} {time_win}). {user_b.get('name')} can mentor you in {learn_str}."
            elif can_teach:
                return f"AI SkillSync: 1-Way Synchronous Teaching ({days_label} {time_win}). You can mentor {user_b.get('name')} in {teach_str}."
            else:
                return f"AI SkillSync: Synchronous time available ({days_label} {time_win}), but low direct skill overlap."
        elif different_hours:
            return f"AI SkillSync: Shared day identified ({different_hours[0]}), but hours differ. Compatibility adjusted. Propose a custom time slot."
        else:
            return f"AI SkillSync: Schedule Mismatch. Free days do not overlap (You: {avail_a_str} vs Peer: {avail_b_str}). Propose a custom meeting time to coordinate."

    try:
        prompt = f"""
        You are a matchmaker AI for a university peer-to-peer skill swap platform.
        Evaluate the skill exchange compatibility and schedule availability for these two students:
        
        Student A ({user_a.get('name')}):
        - Teaches: {[s['skill_name'] for s in user_a.get('skills_teach', [])]}
        - Wants to learn: {[s['skill_name'] for s in user_a.get('skills_learn', [])]}
        - Available Free Time Slots: {avail_a_str}
        
        Student B ({user_b.get('name')}):
        - Teaches: {[s['skill_name'] for s in user_b.get('skills_teach', [])]}
        - Wants to learn: {[s['skill_name'] for s in user_b.get('skills_learn', [])]}
        - Available Free Time Slots: {avail_b_str}
        
        Schedule Overlap Findings:
        - Exact Synchronous Mutual Days Count: {num_sync}
        - Exact Synchronous Slots: {exact_overlaps if exact_overlaps else "None"}
        - Shared Days / Different Hours: {different_hours if different_hours else "None"}
        
        Overlapping Skills:
        - Student A can learn from B: {can_learn if can_learn else "None directly"}
        - Student A can teach to B: {can_teach if can_teach else "None directly"}
        
        Instructions:
        - Provide an accurate, honest, and concise 2-sentence evaluation.
        - If mutual synchronous days >= 3, highlight high compatibility.
        - If mutual synchronous days == 2, note good 2-day synergy.
        - If schedules DO NOT overlap, clearly state schedule conflict and recommend proposing a custom time slot.
        - Ground this ONLY on the provided real data.
        """
        
        import asyncio
        loop = asyncio.get_event_loop()
        response = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt
            )),
            timeout=8.0
        )
        return response.text
    except Exception as e:
        if num_sync >= 2:
            days_label = ", ".join([d.split(" ")[0] for d in exact_overlaps])
            return f"AI SkillSync: {num_sync} mutual synchronous days available ({days_label}) with relevant skills in {learn_str or teach_str}."
        elif num_sync == 1:
            return f"AI SkillSync: 1 mutual synchronous day available ({exact_overlaps[0]}) for {learn_str or teach_str}."
        elif different_hours:
            return f"AI SkillSync: Shared day identified ({different_hours[0]}), but hours differ. Use custom time proposal."
        else:
            return f"AI SkillSync: Schedule Mismatch (-60% Score Reduction). Free hours do not overlap ({avail_a_str} vs {avail_b_str}). Propose a custom time slot."

async def generate_career_roadmap(career_target: str) -> str:
    client = get_gemini_client()
    if not client:
        return "Mock Roadmap: 1. Learn Basics 2. Build Projects 3. Get Hired (Add Gemini Key for real roadmap)"
        
    try:
        prompt = f"""
        You are an expert Career Guide AI for a student.
        The student wants to become a: {career_target}.
        
        Generate a stepped skill roadmap (3-5 steps). For each step, list 2-3 concrete skills they need to learn.
        Keep it structured and concise.
        """
        
        response = client.models.generate_content(
            model='gemini-3.7-flash',
            contents=prompt
        )
        return response.text
    except Exception as e:
        return f"Mock AI: Career roadmap placeholder (AI Error: {str(e)})"

async def generate_session_summary(notes: str) -> str:
    client = get_gemini_client()
    if not client:
        return "Mock Summary: Great session! Keep practicing. (Add Gemini Key for real summary)"
        
    try:
        prompt = f"""
        You are a Learning Companion AI. Based on the following raw session notes from a peer-to-peer learning session, generate a structured debrief with:
        1. Key Takeaways
        2. Suggested Homework / Next Steps
        
        Raw Notes: {notes}
        """
        
        response = client.models.generate_content(
            model='gemini-3.7-flash',
            contents=prompt
        )
        return response.text
    except Exception as e:
        return f"Mock AI: Summary placeholder (AI Error: {str(e)})"

async def generate_campus_insights(all_skills_demand: list, all_skills_supply: list) -> str:
    client = get_gemini_client()
    if not client:
        return "Mock Insights: Trending: Python, UI/UX. (Add Gemini Key for real insights)"
        
    try:
        prompt = f"""
        You are an AI Campus Insights generator.
        Here is a list of skills in demand (wanted by students): {all_skills_demand[:50]}
        Here is a list of skills in supply (taught by students): {all_skills_supply[:50]}
        
        Identify 3 trending skills and 2 supply/demand gaps (e.g., highly requested but rarely taught). Provide a short insight report.
        """
        
        response = client.models.generate_content(
            model='gemini-3.7-flash',
            contents=prompt
        )
        return response.text
    except Exception as e:
        return f"Mock AI: Insights placeholder (AI Error: {str(e)})"



# ════════════════════════════════════════════════════════════
#  7. SKILL MATCHING SERVICE
# ════════════════════════════════════════════════════════════

async def get_deterministic_matches(user_id: str):
    db = get_database()
    from bson import ObjectId
    current_user = await db.users.find_one({"_id": user_id})
    if not current_user and ObjectId.is_valid(user_id):
        current_user = await db.users.find_one({"_id": ObjectId(user_id)})
    
    if not current_user:
        return []
        
    user_teach = [s["skill_name"] for s in current_user.get("skills_teach", [])]
    user_learn = [s["skill_name"] for s in current_user.get("skills_learn", [])]
    
    # Find users who:
    # 1. Teach something current_user wants to learn
    # 2. Want to learn something current_user teaches
    
    pipeline = [
        {
            "$match": {
                "_id": {"$ne": user_id},
                "skills_teach.skill_name": {"$in": user_learn},
                "skills_learn.skill_name": {"$in": user_teach}
            }
        }
    ]
    
    cursor = db.users.aggregate(pipeline)
    matches = await cursor.to_list(length=50)
    
    # Calculate score (Basic logic for now)
    scored_matches = []
    for match in matches:
        score = 50 # Base score for mutual match
        # Could add logic for level match, reputation, etc.
        scored_matches.append({
            "user": match,
            "match_score": score,
            "can_learn": list(set(user_learn) & set([s["skill_name"] for s in match.get("skills_teach", [])])),
            "can_teach": list(set(user_teach) & set([s["skill_name"] for s in match.get("skills_learn", [])]))
        })
        
    # Sort by score descending
    scored_matches.sort(key=lambda x: x["match_score"], reverse=True)
    return scored_matches



# ════════════════════════════════════════════════════════════
#  8. FASTAPI APPLICATION
#     (API route handlers live in backend_api.py)
# ════════════════════════════════════════════════════════════
from backend_api import (
    auth_router, users_router, quests_router,
    reviews_router, ai_router, leaderboard_router,
)

app = FastAPI(
    title="SkillSwap API",
    description="Gamified peer-to-peer skill exchange platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # Restrict to your domain in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_db_client():
    await connect_to_mongo()

@app.on_event("shutdown")
async def shutdown_db_client():
    await close_mongo_connection()

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "message": "SkillSwap API is healthy"}

app.include_router(auth_router,        prefix="/api/auth",        tags=["auth"])
app.include_router(users_router,       prefix="/api/users",       tags=["users"])
app.include_router(quests_router,      prefix="/api/quests",      tags=["quests"])
app.include_router(reviews_router,     prefix="/api/reviews",     tags=["reviews"])
app.include_router(ai_router,          prefix="/api/ai",          tags=["ai"])
app.include_router(leaderboard_router, prefix="/api/leaderboard", tags=["leaderboard"])

# Serve the frontend at http://localhost:8000/
_frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
if os.path.exists(_frontend_dir):
    app.mount("/", StaticFiles(directory=_frontend_dir, html=True), name="frontend")
