from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime
from app.models.users import PyObjectId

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
