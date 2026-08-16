from typing import Optional, List
from pydantic import BaseModel, Field

class PyObjectId(str):
    @classmethod
    def __get_pydantic_core_schema__(cls, _source_type, _handler):
        from pydantic_core import core_schema
        return core_schema.str_schema()

class SkillItem(BaseModel):
    skill_name: str
    level: int

class AvailabilitySlot(BaseModel):
    day: str
    start_time: str
    end_time: str

class UserBase(BaseModel):
    name: str
    email: str
    department: Optional[str] = None
    year: Optional[int] = None
    bio: Optional[str] = None
    avatar: Optional[str] = None
    skills_teach: List[SkillItem] = []
    skills_learn: List[SkillItem] = []
    availability: List[AvailabilitySlot] = []

class UserCreate(UserBase):
    password: str

class UserUpdate(BaseModel):
    name: Optional[str] = None
    department: Optional[str] = None
    year: Optional[int] = None
    bio: Optional[str] = None
    avatar: Optional[str] = None
    skills_teach: Optional[List[SkillItem]] = None
    skills_learn: Optional[List[SkillItem]] = None
    availability: Optional[List[AvailabilitySlot]] = None

class UserInDB(UserBase):
    id: Optional[PyObjectId] = Field(alias="_id", default=None)
    password_hash: str
    xp: int = 0
    coins: int = 0
    level: int = 1
    level_title: str = "Rookie"
    reputation: float = 0.0
    rating: float = 0.0
    review_count: int = 0
    badges: List[str] = []

class UserResponse(UserBase):
    id: Optional[PyObjectId] = Field(alias="_id", default=None)
    xp: int
    coins: int
    level: int
    level_title: str
    reputation: float
    rating: float
    review_count: int
    badges: List[str]

    class Config:
        populate_by_name = True
