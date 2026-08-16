from fastapi import APIRouter, Depends, HTTPException, Body
from typing import Any, List
from app.api.deps import get_current_user
from app.core.database import get_database
from app.agents import gemini
from app.services.matching import get_deterministic_matches
from bson import ObjectId

router = APIRouter()

@router.get("/skillswap-match")
async def get_matches(current_user: dict = Depends(get_current_user)) -> Any:
    # 1. Deterministic Matching
    matches = await get_deterministic_matches(str(current_user["_id"]))
    
    if not matches:
        return {"matches": []}
        
    # 2. AI Synthesis for the top match
    top_match = matches[0]
    explanation = await gemini.generate_skillswap_match_explanation(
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
    roadmap = await gemini.generate_career_roadmap(career_target)
    return {"roadmap": roadmap}

@router.post("/session-summary")
async def get_session_summary(notes: str = Body(..., embed=True)) -> Any:
    summary = await gemini.generate_session_summary(notes)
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

    explanation = await gemini.generate_skillswap_match_explanation(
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
        
    insights = await gemini.generate_campus_insights(demand, supply)
    return {"insights": insights}
