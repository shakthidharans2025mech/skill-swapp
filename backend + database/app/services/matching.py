from app.core.database import get_database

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
