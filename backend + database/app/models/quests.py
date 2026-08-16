from typing import Optional, List
from pydantic import BaseModel, Field
from app.models.users import PyObjectId

class QuestBase(BaseModel):
    initiator_id: PyObjectId
    receiver_id: PyObjectId
    initiator_teaches: str
    receiver_teaches: str
    status: str = "PENDING"
    time_slots: List[str] = []
    session_notes: Optional[str] = None

class QuestCreate(BaseModel):
    receiver_id: str
    initiator_teaches: str
    receiver_teaches: str
    time_slots: List[str]
    session_notes: Optional[str] = None

class QuestInDB(QuestBase):
    id: Optional[PyObjectId] = Field(alias="_id", default=None)

class QuestResponse(QuestInDB):
    class Config:
        populate_by_name = True
