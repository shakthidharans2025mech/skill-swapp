import json
from google import genai
from app.core.config import settings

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
