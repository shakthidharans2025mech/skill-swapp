"""
SkillSwap — backend_api.py
============================
File 2 of 2 : All API Route Handlers (Auth, Users, Quests, Reviews, AI, Leaderboard)
This file is imported by backend_core.py — do NOT run it directly.
"""

# ── Imports ───────────────────────────────────────────────────────────────
from fastapi import APIRouter, Depends, HTTPException, status, Body
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from typing import List, Any, Optional
from datetime import datetime, timedelta
from bson import ObjectId

# Re-import everything needed from backend_core
from backend_core import (
    settings,
    get_database, get_password_hash, verify_password, create_access_token,
    calculate_level, award_completion_rewards,
    generate_skillswap_match_explanation, generate_career_roadmap, generate_campus_insights,
    get_deterministic_matches, compute_match_analytics,
    UserCreate, UserUpdate, UserResponse,
    QuestCreate, QuestResponse,
    ReviewCreate, ReviewResponse,
)


# ════════════════════════════════════════════════════════════
#  AUTH DEPENDENCY
# ════════════════════════════════════════════════════════════
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    db = get_database()
    user = await db.users.find_one({"_id": user_id})
    if not user and ObjectId.is_valid(user_id):
        user = await db.users.find_one({"_id": ObjectId(user_id)})
    if user is None:
        raise credentials_exception
    return user


# ════════════════════════════════════════════════════════════
#  1. AUTH ROUTER  (/api/auth)
# ════════════════════════════════════════════════════════════
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta
from typing import Any

auth_router = APIRouter()
router = auth_router  # alias for decorator use

@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(user_in: UserCreate) -> Any:
    db = get_database()
    user_exists = await db.users.find_one({"email": user_in.email})
    if user_exists:
        raise HTTPException(
            status_code=400,
            detail="The user with this email already exists in the system.",
        )
    
    user_dict = user_in.dict()
    password = user_dict.pop("password")
    user_dict["password_hash"] = get_password_hash(password)
    
    # Defaults
    user_dict["xp"] = 0
    user_dict["coins"] = 0
    user_dict["level"] = 1
    user_dict["level_title"] = "Rookie"
    user_dict["reputation"] = 0.0
    user_dict["rating"] = 0.0
    user_dict["review_count"] = 0
    user_dict["badges"] = []
    
    new_user = await db.users.insert_one(user_dict)
    created_user = await db.users.find_one({"_id": new_user.inserted_id})
    return created_user

@router.post("/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends()) -> Any:
    db = get_database()
    user = await db.users.find_one({"email": form_data.username})
    if not user:
        raise HTTPException(status_code=400, detail="Incorrect email or password")
        
    if not verify_password(form_data.password, user["password_hash"]):
        raise HTTPException(status_code=400, detail="Incorrect email or password")
        
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user["_id"])}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=UserResponse)
async def read_user_me(current_user: dict = Depends(get_current_user)) -> Any:
    return current_user



# ════════════════════════════════════════════════════════════
#  2. USERS ROUTER  (/api/users)
# ════════════════════════════════════════════════════════════
from fastapi import APIRouter, Depends, HTTPException
from typing import List, Any
from bson import ObjectId

users_router = APIRouter()
router = users_router  # alias for decorator use

@router.get("", response_model=List[UserResponse])
@router.get("/", response_model=List[UserResponse])
async def read_users(skip: int = 0, limit: int = 100) -> Any:
    db = get_database()
    users_cursor = db.users.find().skip(skip).limit(limit)
    users = await users_cursor.to_list(length=limit)
    return users

@router.get("/{user_id}", response_model=UserResponse)
async def read_user_by_id(user_id: str) -> Any:
    db = get_database()
    user = await db.users.find_one({"_id": user_id})
    if not user and ObjectId.is_valid(user_id):
        user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    user_in: UserUpdate,
    current_user: dict = Depends(get_current_user)
) -> Any:
    if str(current_user["_id"]) != str(user_id):
        raise HTTPException(status_code=403, detail="Not enough permissions")
        
    db = get_database()
    update_data = {k: v for k, v in user_in.dict(exclude_unset=True).items() if v is not None}
    
    if update_data:
        await db.users.update_one(
            {"_id": user_id},
            {"$set": update_data}
        )
        if ObjectId.is_valid(user_id):
            await db.users.update_one(
                {"_id": ObjectId(user_id)},
                {"$set": update_data}
            )
        
    updated_user = await db.users.find_one({"_id": user_id})
    if not updated_user and ObjectId.is_valid(user_id):
        updated_user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not updated_user:
        raise HTTPException(status_code=404, detail="User not found")
    return updated_user




# ════════════════════════════════════════════════════════════
#  3. QUESTS ROUTER  (/api/quests)
# ════════════════════════════════════════════════════════════
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Any
from bson import ObjectId

quests_router = APIRouter()
router = quests_router  # alias for decorator use


@router.get("/my", response_model=List[QuestResponse])
async def get_my_quests(
    current_user: dict = Depends(get_current_user)
) -> Any:
    """Return all quests where current user is initiator or receiver."""
    db = get_database()
    uid = str(current_user["_id"])
    all_quests = await db.quests.find().to_list(length=200)
    my_quests = [
        q for q in all_quests
        if str(q.get("initiator_id", "")) == uid or str(q.get("receiver_id", "")) == uid
    ]
    return my_quests

@router.post("", response_model=QuestResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=QuestResponse, status_code=status.HTTP_201_CREATED)
async def create_quest(
    quest_in: QuestCreate,
    current_user: dict = Depends(get_current_user)
) -> Any:
    db = get_database()
    quest_dict = quest_in.dict()
    quest_dict["initiator_id"] = str(current_user["_id"])
    quest_dict["status"] = "PENDING"
    
    new_quest = await db.quests.insert_one(quest_dict)
    created_quest = await db.quests.find_one({"_id": new_quest.inserted_id})
    return created_quest

@router.put("/{quest_id}/status", response_model=QuestResponse)
async def update_quest_status(
    quest_id: str,
    status: str,
    current_user: dict = Depends(get_current_user)
) -> Any:
    db = get_database()
    quest = await db.quests.find_one({"_id": quest_id})
    if not quest and ObjectId.is_valid(quest_id):
        quest = await db.quests.find_one({"_id": ObjectId(quest_id)})
        
    if not quest:
        raise HTTPException(status_code=404, detail="Quest not found")
        
    # Check permissions (only initiator or receiver can update)
    cur_id = str(current_user["_id"])
    if cur_id not in [str(quest.get("initiator_id", "")), str(quest.get("receiver_id", ""))]:
        raise HTTPException(status_code=403, detail="Not enough permissions")
        
    # Update status
    valid_statuses = ["PENDING", "ACCEPTED", "REJECTED", "SCHEDULED", "IN_PROGRESS", "COMPLETED"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail="Invalid status")
        
    await db.quests.update_one(
        {"_id": quest_id},
        {"$set": {"status": status}}
    )
    if ObjectId.is_valid(quest_id):
        await db.quests.update_one(
            {"_id": ObjectId(quest_id)},
            {"$set": {"status": status}}
        )
    
    # If COMPLETED, trigger gamification engine
    if status == "COMPLETED":
        await award_completion_rewards(str(quest["initiator_id"]), str(quest["receiver_id"]))
        
    updated_quest = await db.quests.find_one({"_id": quest_id})
    if not updated_quest and ObjectId.is_valid(quest_id):
        updated_quest = await db.quests.find_one({"_id": ObjectId(quest_id)})
    return updated_quest



# ════════════════════════════════════════════════════════════
#  4. REVIEWS ROUTER  (/api/reviews)
# ════════════════════════════════════════════════════════════
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Any
from datetime import datetime
from bson import ObjectId

reviews_router = APIRouter()
router = reviews_router  # alias for decorator use

@router.post("", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def create_review(
    review_in: ReviewCreate,
    current_user: dict = Depends(get_current_user)
) -> Any:
    db = get_database()
    reviewer_id = str(current_user["_id"])
    reviewed_id = str(review_in.reviewed_id)

    if reviewer_id == reviewed_id:
        raise HTTPException(
            status_code=400,
            detail="You cannot review yourself."
        )

    # Check that reviewed user exists
    target_user = await db.users.find_one({"_id": reviewed_id})
    if not target_user and ObjectId.is_valid(reviewed_id):
        target_user = await db.users.find_one({"_id": ObjectId(reviewed_id)})
    
    if not target_user:
        raise HTTPException(status_code=404, detail="Target student user not found.")

    review_dict = review_in.dict()
    review_dict["reviewer_id"] = reviewer_id
    review_dict["created_at"] = datetime.utcnow().strftime("%Y-%m-%d %H:%M")

    # Insert review
    new_rev = await db.reviews.insert_one(review_dict)
    
    # Recalculate average rating & review count for reviewed user
    all_target_reviews = await db.reviews.find({"reviewed_id": reviewed_id}).to_list(length=500)
    if not all_target_reviews and ObjectId.is_valid(reviewed_id):
        all_target_reviews = await db.reviews.find({"reviewed_id": ObjectId(reviewed_id)}).to_list(length=500)

    if all_target_reviews:
        ratings = [r.get("rating", 5) for r in all_target_reviews]
        avg_rating = round(sum(ratings) / len(ratings), 2)
        rev_count = len(ratings)
    else:
        avg_rating = float(review_in.rating)
        rev_count = 1

    # Reward reviewed user (+50 XP, +20 Coins)
    target_xp = target_user.get("xp", 0) + 50
    target_coins = target_user.get("coins", 0) + 20
    target_lvl, target_title = calculate_level(target_xp)
    target_badges = target_user.get("badges", [])
    if rev_count >= 5 and "Top Rated" not in target_badges:
        target_badges.append("Top Rated")

    await db.users.update_one(
        {"_id": reviewed_id},
        {"$set": {
            "rating": avg_rating,
            "reputation": avg_rating,
            "review_count": rev_count,
            "xp": target_xp,
            "coins": target_coins,
            "level": target_lvl,
            "level_title": target_title,
            "badges": target_badges
        }}
    )
    if ObjectId.is_valid(reviewed_id):
        await db.users.update_one(
            {"_id": ObjectId(reviewed_id)},
            {"$set": {
                "rating": avg_rating,
                "reputation": avg_rating,
                "review_count": rev_count,
                "xp": target_xp,
                "coins": target_coins,
                "level": target_lvl,
                "level_title": target_title,
                "badges": target_badges
            }}
        )

    # Reward reviewer (+25 XP, +10 Coins)
    reviewer_xp = current_user.get("xp", 0) + 25
    reviewer_coins = current_user.get("coins", 0) + 10
    reviewer_lvl, reviewer_title = calculate_level(reviewer_xp)
    reviewer_badges = current_user.get("badges", [])
    if "Reviewer" not in reviewer_badges:
        reviewer_badges.append("Reviewer")

    await db.users.update_one(
        {"_id": reviewer_id},
        {"$set": {
            "xp": reviewer_xp,
            "coins": reviewer_coins,
            "level": reviewer_lvl,
            "level_title": reviewer_title,
            "badges": reviewer_badges
        }}
    )
    if ObjectId.is_valid(reviewer_id):
        await db.users.update_one(
            {"_id": ObjectId(reviewer_id)},
            {"$set": {
                "xp": reviewer_xp,
                "coins": reviewer_coins,
                "level": reviewer_lvl,
                "level_title": reviewer_title,
                "badges": reviewer_badges
            }}
        )

    # If quest_id is provided, mark quest as COMPLETED if not already
    if review_in.quest_id:
        q_id = review_in.quest_id
        await db.quests.update_one(
            {"_id": q_id},
            {"$set": {"status": "COMPLETED"}}
        )
        if ObjectId.is_valid(q_id):
            await db.quests.update_one(
                {"_id": ObjectId(q_id)},
                {"$set": {"status": "COMPLETED"}}
            )

    created_doc = await db.reviews.find_one({"_id": new_rev.inserted_id})
    created_doc["reviewer_name"] = current_user.get("name", "Peer")
    created_doc["reviewed_name"] = target_user.get("name", "Peer")
    return created_doc

@router.get("/my", response_model=List[ReviewResponse])
async def get_my_reviews(current_user: dict = Depends(get_current_user)) -> Any:
    db = get_database()
    uid = str(current_user["_id"])
    
    all_reviews = await db.reviews.find().to_list(length=500)
    all_users = await db.users.find().to_list(length=500)
    user_map = {str(u["_id"]): u.get("name", "Student") for u in all_users}
    
    my_reviews = []
    for r in all_reviews:
        rev_er = str(r.get("reviewer_id", ""))
        rev_ed = str(r.get("reviewed_id", ""))
        if rev_er == uid or rev_ed == uid:
            r_copy = dict(r)
            r_copy["reviewer_name"] = user_map.get(rev_er, "Student")
            r_copy["reviewed_name"] = user_map.get(rev_ed, "Student")
            my_reviews.append(r_copy)
            
    return my_reviews

@router.get("/user/{user_id}", response_model=List[ReviewResponse])
async def get_user_reviews(user_id: str) -> Any:
    db = get_database()
    all_reviews = await db.reviews.find().to_list(length=500)
    all_users = await db.users.find().to_list(length=500)
    user_map = {str(u["_id"]): u.get("name", "Student") for u in all_users}
    
    user_reviews = []
    for r in all_reviews:
        if str(r.get("reviewed_id", "")) == str(user_id):
            r_copy = dict(r)
            r_copy["reviewer_name"] = user_map.get(str(r.get("reviewer_id", "")), "Student")
            r_copy["reviewed_name"] = user_map.get(str(r.get("reviewed_id", "")), "Student")
            user_reviews.append(r_copy)
            
    return user_reviews



# ════════════════════════════════════════════════════════════
#  5. AI ROUTER  (/api/ai)
# ════════════════════════════════════════════════════════════
from fastapi import APIRouter, Depends, HTTPException, Body
from typing import Any, List
from app.agents import gemini
from bson import ObjectId

ai_router = APIRouter()
router = ai_router  # alias for decorator use

@router.get("/skillswap-match")
async def get_matches(current_user: dict = Depends(get_current_user)) -> Any:
    # 1. Deterministic Matching
    matches = await get_deterministic_matches(str(current_user["_id"]))
    
    if not matches:
        return {"matches": []}
        
    # 2. AI Synthesis for the top match
    top_match = matches[0]
    explanation = await generate_skillswap_match_explanation(
        user_a=current_user,
        user_b=top_match["user"]
    )
    
    # Serialize ObjectId for JSON response
    for m in matches:
        m["user"]["_id"] = str(m["user"]["_id"])
    
    return {
        "top_match_explanation": explanation,
        "matches": matches
    }

@router.post("/career")
async def get_career_roadmap(career_target: str = Body(..., embed=True)) -> Any:
    roadmap = await generate_career_roadmap(career_target)
    return {"roadmap": roadmap}

@router.post("/session-summary")
async def get_session_summary(notes: str = Body(..., embed=True)) -> Any:
    summary = await generate_skillswap_match_explanation(notes)
    return {"summary": summary}

DAY_ALIASES = {
    "mon": "Mon", "monday": "Mon",
    "tue": "Tue", "tues": "Tue", "tuesday": "Tue",
    "wed": "Wed", "wednesday": "Wed",
    "thu": "Thu", "thur": "Thu", "thurs": "Thu", "thursday": "Thu",
    "fri": "Fri", "friday": "Fri",
    "sat": "Sat", "saturday": "Sat",
    "sun": "Sun", "sunday": "Sun"
}

DAY_ORDER = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

def parse_slot_days(day_str: str):
    if not day_str:
        return []
    raw_tokens = [d.strip().lower() for d in day_str.replace("/", ",").replace("&", ",").split(",") if d.strip()]
    canonical = []
    for t in raw_tokens:
        if t in DAY_ALIASES:
            canonical.append(DAY_ALIASES[t])
        else:
            matched = False
            for k, v in DAY_ALIASES.items():
                if t.startswith(k):
                    canonical.append(v)
                    matched = True
                    break
            if not matched:
                canonical.append(t.title())
    return list(dict.fromkeys(canonical))

def get_day_schedules(slots):
    day_map = {}
    for s in slots:
        days = parse_slot_days(s.get("day", ""))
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

def compute_match_analytics(current_user: dict, target_user: dict):
    user_a_learn = [s.get('skill_name', '').strip() for s in current_user.get('skills_learn', []) if s.get('skill_name')]
    user_a_teach = [s.get('skill_name', '').strip() for s in current_user.get('skills_teach', []) if s.get('skill_name')]
    user_b_teach = [s.get('skill_name', '').strip() for s in target_user.get('skills_teach', []) if s.get('skill_name')]
    user_b_learn = [s.get('skill_name', '').strip() for s in target_user.get('skills_learn', []) if s.get('skill_name')]

    can_learn = [s for s in user_b_teach if any(l.lower() in s.lower() or s.lower() in l.lower() for l in user_a_learn)]
    can_teach = [s for s in user_a_teach if any(l.lower() in s.lower() or s.lower() in l.lower() for l in user_b_learn)]

    slots_a = current_user.get("availability", [])
    slots_b = target_user.get("availability", [])

    avail_a_str = ", ".join([f"{s.get('day')} ({s.get('start_time')}-{s.get('end_time')})" for s in slots_a if s.get('day')]) or "Flexible Schedule"
    avail_b_str = ", ".join([f"{s.get('day')} ({s.get('start_time')}-{s.get('end_time')})" for s in slots_b if s.get('day')]) or "Flexible Schedule"

    mutual_sync_days, shared_diff_hours_days = calculate_schedule_overlap(slots_a, slots_b)
    num_sync_days = len(mutual_sync_days)

    synergies = []
    challenges = []

    # 1. Base Skill Compatibility Calculation
    if len(can_learn) > 0 and len(can_teach) > 0:
        match_type = "two_way"
        synergies.append("🎯 Direct 2-Way Skill Swap")
        synergies.append(f"📚 You Learn: {', '.join(can_learn)}")
        synergies.append(f"💡 You Teach: {', '.join(can_teach)}")
    elif len(can_learn) > 0:
        match_type = "one_way_learn"
        synergies.append(f"📚 You Learn: {', '.join(can_learn)}")
        challenges.append("⚠️ 1-Way Mentorship: Peer has different learning goals")
    elif len(can_teach) > 0:
        match_type = "one_way_teach"
        synergies.append(f"💡 You Teach: {', '.join(can_teach)}")
        challenges.append("⚠️ 1-Way Mentorship: Peer teaches skills outside your active goals")
    else:
        match_type = "low_synergy"
        challenges.append("❌ Low Direct Skill Synergy: No overlapping learning/teaching goals")

    # 2. Schedule Evaluation & User Scoring Rules:
    # If mutual synchronous slot exists: High Compatibility (80% - 98%)
    # If same day but different hours: 50% - 75% tier (65% for 2-way swap)
    # If different days (schedule conflict): 50% - 75% tier (58% for 2-way swap, with time proposal notice)
    
    if num_sync_days >= 1:
        if match_type == "two_way":
            score = 92 + min(6, (len(can_learn) + len(can_teach)) * 2)  # 92% - 98%
        elif match_type == "one_way_learn":
            score = 82 + min(4, len(can_learn) * 2)                     # 82% - 86%
        elif match_type == "one_way_teach":
            score = 80 + min(4, len(can_teach) * 2)                     # 80% - 84%
        else:
            # low_synergy with matching time: moderate score since time works but skills don't overlap much
            score = 30 + min(5, len(user_b_teach))                      # 30% - 35%

        days_summary = ", ".join([d.split(" ")[0] for d in mutual_sync_days])
        time_win = mutual_sync_days[0].split(" ", 1)[1] if " " in mutual_sync_days[0] else ""
        schedule_status = f"⚡ Live Synchronous Slot: {days_summary} {time_win}"
        synergies.append(f"⚡ Live Synchronous Availability ({days_summary} {time_win})")
        has_overlap = True
        exact_match = True

    elif shared_diff_hours_days:
        # Same day, but different non-overlapping hours -> Drastically reduced score (15% - 28%)
        if match_type == "two_way":
            score = 28
        elif match_type.startswith("one_way"):
            score = 22
        else:
            score = 15
        challenges.append(f"❌ Schedule Mismatch: Same day ({shared_diff_hours_days[0]}) but hours do not overlap (-70% Score Reduction)")
        schedule_status = f"⚠️ Shared Day / Different Hours ({', '.join(shared_diff_hours_days[:2])})"
        has_overlap = True
        exact_match = False

    elif not slots_a or not slots_b:
        # Incomplete schedule profile
        score = 18 if match_type == "two_way" else 12
        challenges.append("❌ Missing Schedule: Free hours not configured")
        schedule_status = "⚠️ Incomplete schedule profile"
        has_overlap = False
        exact_match = False

    else:
        # COMPLETE SCHEDULE CONFLICT: Zero shared days -> Drastically reduced score (10% - 22%)
        if match_type == "two_way":
            score = 22  # Drastically reduced despite 2-way skills
            challenges.append("❌ Severe Schedule Conflict: Days do not match (-75% Score Reduction)")
        elif match_type == "one_way_learn":
            score = 16
            challenges.append("❌ Severe Schedule Conflict: Zero overlapping free days (-80% Score Reduction)")
        elif match_type == "one_way_teach":
            score = 16
            challenges.append("❌ Severe Schedule Conflict: Zero overlapping free days (-80% Score Reduction)")
        else:
            score = 10
            challenges.append("❌ Zero Skill Synergy + Severe Schedule Conflict")

        a_day = slots_a[0].get('day', 'Not set') if slots_a else 'Not set'
        b_day = slots_b[0].get('day', 'Not set') if slots_b else 'Not set'
        schedule_status = f"❌ Schedule Conflict: No mutual free days (You: {a_day} vs Peer: {b_day})"
        has_overlap = False
        exact_match = False

    # 3. Rating & Department Modifiers
    target_rating = float(target_user.get("rating", 0.0) or 0.0)
    if target_rating >= 4.8:
        synergies.append(f"⭐ {target_rating:.1f} Highly Rated Peer")
    elif target_rating == 0.0:
        challenges.append("🆕 New Student (No Peer Reviews Yet)")

    if target_user.get("department") == current_user.get("department") and target_user.get("department"):
        synergies.append(f"🏛️ Department Peer ({target_user.get('department')})")
    elif target_user.get("department"):
        synergies.append(f"🌐 Interdisciplinary ({target_user.get('department')})")

    final_score = max(15, min(98, round(score)))

    return {
        "score": final_score,
        "match_type": match_type,
        "can_learn": can_learn,
        "can_teach": can_teach,
        "user_a_availability": avail_a_str,
        "user_b_availability": avail_b_str,
        "schedule_overlap": schedule_status,
        "has_schedule_overlap": has_overlap,
        "has_exact_time_match": exact_match,
        "mutual_sync_days_count": num_sync_days,
        "synergies": synergies,
        "challenges": challenges
    }


@router.get("/explain-match/{target_user_id}")
async def explain_match(target_user_id: str, current_user: dict = Depends(get_current_user)) -> Any:
    db = get_database()
    target_user = await db.users.find_one({"_id": target_user_id})
    if not target_user:
        try:
            target_user = await db.users.find_one({"_id": ObjectId(target_user_id)})
        except:
            pass
            
    if not target_user:
        raise HTTPException(status_code=404, detail="Target user not found")
        
    analytics = compute_match_analytics(current_user, target_user)

    explanation = await generate_skillswap_match_explanation(
        user_a=current_user,
        user_b=target_user
    )
    
    return {
        **analytics,
        "explanation": explanation
    }

@router.get("/batch-match")
async def batch_match(current_user: dict = Depends(get_current_user)) -> Any:
    db = get_database()
    all_users = await db.users.find().to_list(length=200)
    current_id = str(current_user.get("_id", ""))

    results = {}
    for target in all_users:
        t_id = str(target.get("_id", ""))
        if t_id == current_id:
            continue
        
        analytics = compute_match_analytics(current_user, target)
        
        # Fast realistic explanation for batch
        can_learn = analytics["can_learn"]
        can_teach = analytics["can_teach"]
        avail_a = analytics["user_a_availability"]
        avail_b = analytics["user_b_availability"]
        t_name = target.get('name', 'Peer')
        
        if analytics["has_exact_time_match"]:
            if analytics["match_type"] == "two_way":
                explanation = f"AI SkillSync: Excellent 2-Way Synchronous Match! {t_name} teaches {', '.join(can_learn)} and wants to learn {', '.join(can_teach)}. Live overlapping slot: {analytics['schedule_overlap']}."
            elif analytics["match_type"] == "one_way_learn":
                explanation = f"AI SkillSync: 1-Way Synchronous Mentorship. {t_name} can mentor you in {', '.join(can_learn)}. Live overlapping slot: {analytics['schedule_overlap']}."
            elif analytics["match_type"] == "one_way_teach":
                explanation = f"AI SkillSync: 1-Way Synchronous Teaching. You can teach {', '.join(can_teach)} to {t_name}. Live overlapping slot: {analytics['schedule_overlap']}."
            else:
                explanation = f"AI SkillSync: Live synchronous slot available ({analytics['schedule_overlap']}), but low direct skill overlap."
        elif analytics["has_schedule_overlap"]:
            explanation = f"AI SkillSync: Schedule Adjustment Needed. Shared days exist ({analytics['schedule_overlap']}), but hours differ. Score reduced. Propose a custom time slot."
        else:
            explanation = f"AI SkillSync: Schedule Mismatch (-60% Score Reduction). Free hours do not overlap ({avail_a} vs {avail_b}). Propose a custom meeting time to coordinate."

        results[t_id] = {
            **analytics,
            "explanation": explanation
        }

    return {"results": results}

@router.get("/campus-insights")
async def get_campus_insights() -> Any:
    db = get_database()
    
    # Aggregate all skills
    users = await db.users.find().to_list(length=1000)
    demand = []
    supply = []
    
    for u in users:
        demand.extend([s["skill_name"] for s in u.get("skills_learn", [])])
        supply.extend([s["skill_name"] for s in u.get("skills_teach", [])])
        
    insights = await generate_campus_insights(demand, supply)
    return {"insights": insights}



# ════════════════════════════════════════════════════════════
#  6. LEADERBOARD ROUTER  (/api/leaderboard)
# ════════════════════════════════════════════════════════════
from fastapi import APIRouter
from typing import List, Any

leaderboard_router = APIRouter()
router = leaderboard_router  # alias for decorator use

@router.get("", response_model=List[UserResponse])
@router.get("/", response_model=List[UserResponse])
async def get_leaderboard(limit: int = 10) -> Any:
    db = get_database()
    # Sort by xp descending, then level descending
    users_cursor = db.users.find().sort([("xp", -1), ("level", -1)]).limit(limit)
    users = await users_cursor.to_list(length=limit)
    return users

