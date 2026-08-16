from app.core.database import get_database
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
