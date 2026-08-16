from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Any
from app.models.quests import QuestCreate, QuestResponse
from app.core.database import get_database
from app.api.deps import get_current_user
from bson import ObjectId

router = APIRouter()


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
        from app.services.gamification import award_completion_rewards
        await award_completion_rewards(str(quest["initiator_id"]), str(quest["receiver_id"]))
        
    updated_quest = await db.quests.find_one({"_id": quest_id})
    if not updated_quest and ObjectId.is_valid(quest_id):
        updated_quest = await db.quests.find_one({"_id": ObjectId(quest_id)})
    return updated_quest
