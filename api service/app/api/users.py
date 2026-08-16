from fastapi import APIRouter, Depends, HTTPException
from typing import List, Any
from app.models.users import UserResponse, UserUpdate
from app.core.database import get_database
from app.api.deps import get_current_user
from bson import ObjectId

router = APIRouter()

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

