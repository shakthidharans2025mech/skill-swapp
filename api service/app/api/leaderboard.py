from fastapi import APIRouter
from typing import List, Any
from app.models.users import UserResponse
from app.core.database import get_database

router = APIRouter()

@router.get("", response_model=List[UserResponse])
@router.get("/", response_model=List[UserResponse])
async def get_leaderboard(limit: int = 10) -> Any:
    db = get_database()
    # Sort by xp descending, then level descending
    users_cursor = db.users.find().sort([("xp", -1), ("level", -1)]).limit(limit)
    users = await users_cursor.to_list(length=limit)
    return users
