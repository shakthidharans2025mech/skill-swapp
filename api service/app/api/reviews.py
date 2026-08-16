from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Any
from datetime import datetime
from bson import ObjectId
from app.models.reviews import ReviewCreate, ReviewResponse
from app.core.database import get_database
from app.api.deps import get_current_user
from app.services.gamification import calculate_level

router = APIRouter()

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
