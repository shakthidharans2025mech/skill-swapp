"""
Database Seed Script for SkillSwap (JSON Database version)
============================================================
Run this script ONCE to populate the database with sample users/data.

Usage:
    cd backend
    venv\Scripts\python.exe seed_database.py
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bcrypt

def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

SAMPLE_USERS = [
    {
        "name": "Priya Sharma",
        "email": "priya@example.com",
        "password": "password123",
        "department": "Computer Science",
        "year": 3,
        "bio": "Passionate about web development and machine learning. Love teaching Python!",
        "avatar": None,
        "skills_teach": [
            {"skill_name": "Python", "level": 5},
            {"skill_name": "Machine Learning", "level": 4},
            {"skill_name": "FastAPI", "level": 4},
        ],
        "skills_learn": [
            {"skill_name": "UI/UX Design", "level": 1},
            {"skill_name": "Graphic Design", "level": 1},
        ],
        "availability": [
            {"day": "Monday", "start_time": "14:00", "end_time": "17:00"},
            {"day": "Wednesday", "start_time": "10:00", "end_time": "12:00"},
        ],
        "xp": 650, "coins": 200, "level": 4, "level_title": "Adept",
        "reputation": 4.8, "rating": 4.9, "review_count": 12,
        "badges": ["First Quest", "Mentor", "Popular"],
    },
    {
        "name": "Arjun Patel",
        "email": "arjun@example.com",
        "password": "password123",
        "department": "Design",
        "year": 2,
        "bio": "UI/UX enthusiast and Figma expert. Looking to learn programming basics.",
        "avatar": None,
        "skills_teach": [
            {"skill_name": "UI/UX Design", "level": 5},
            {"skill_name": "Graphic Design", "level": 5},
            {"skill_name": "Figma", "level": 5},
        ],
        "skills_learn": [
            {"skill_name": "Python", "level": 1},
            {"skill_name": "JavaScript", "level": 2},
        ],
        "availability": [
            {"day": "Tuesday", "start_time": "09:00", "end_time": "12:00"},
            {"day": "Thursday", "start_time": "14:00", "end_time": "16:00"},
        ],
        "xp": 420, "coins": 150, "level": 3, "level_title": "Apprentice",
        "reputation": 4.6, "rating": 4.7, "review_count": 8,
        "badges": ["First Quest", "Creative"],
    },
    {
        "name": "Sneha Reddy",
        "email": "sneha@example.com",
        "password": "password123",
        "department": "Electronics",
        "year": 4,
        "bio": "Embedded systems and IoT developer. Also great at Math tutoring!",
        "avatar": None,
        "skills_teach": [
            {"skill_name": "Arduino", "level": 5},
            {"skill_name": "IoT", "level": 4},
            {"skill_name": "Mathematics", "level": 5},
            {"skill_name": "C++", "level": 4},
        ],
        "skills_learn": [
            {"skill_name": "Machine Learning", "level": 2},
            {"skill_name": "Python", "level": 2},
        ],
        "availability": [
            {"day": "Friday", "start_time": "15:00", "end_time": "18:00"},
            {"day": "Saturday", "start_time": "10:00", "end_time": "13:00"},
        ],
        "xp": 1200, "coins": 400, "level": 5, "level_title": "Expert",
        "reputation": 4.9, "rating": 5.0, "review_count": 25,
        "badges": ["First Quest", "Expert Mentor", "Top Rated", "Streak 30"],
    },
    {
        "name": "Rahul Verma",
        "email": "rahul@example.com",
        "password": "password123",
        "department": "Business",
        "year": 2,
        "bio": "Business student with strong skills in Excel and data analysis.",
        "avatar": None,
        "skills_teach": [
            {"skill_name": "Excel", "level": 5},
            {"skill_name": "Data Analysis", "level": 4},
            {"skill_name": "Public Speaking", "level": 4},
        ],
        "skills_learn": [
            {"skill_name": "Python", "level": 1},
            {"skill_name": "Machine Learning", "level": 1},
            {"skill_name": "JavaScript", "level": 1},
        ],
        "availability": [
            {"day": "Monday", "start_time": "11:00", "end_time": "13:00"},
            {"day": "Wednesday", "start_time": "16:00", "end_time": "18:00"},
        ],
        "xp": 80, "coins": 30, "level": 2, "level_title": "Novice",
        "reputation": 4.2, "rating": 4.3, "review_count": 2,
        "badges": ["First Quest"],
    },
    {
        "name": "Kavya Nair",
        "email": "kavya@example.com",
        "password": "password123",
        "department": "Computer Science",
        "year": 1,
        "bio": "First year CS student eager to learn and teach what I know.",
        "avatar": None,
        "skills_teach": [
            {"skill_name": "JavaScript", "level": 3},
            {"skill_name": "HTML/CSS", "level": 4},
            {"skill_name": "React", "level": 3},
        ],
        "skills_learn": [
            {"skill_name": "Python", "level": 1},
            {"skill_name": "Data Analysis", "level": 1},
            {"skill_name": "UI/UX Design", "level": 2},
        ],
        "availability": [
            {"day": "Tuesday", "start_time": "13:00", "end_time": "16:00"},
            {"day": "Thursday", "start_time": "10:00", "end_time": "12:00"},
        ],
        "xp": 200, "coins": 75, "level": 3, "level_title": "Apprentice",
        "reputation": 4.5, "rating": 4.6, "review_count": 4,
        "badges": ["First Quest", "Quick Learner"],
    },
]


async def seed():
    from app.core.database import connect_to_mongo, get_database

    print("\n=== SkillSwap Database Seeding ===\n")
    await connect_to_mongo()
    db = get_database()

    # Clear existing data
    await db.users.drop()
    await db.quests.drop()
    await db.reviews.drop()
    print("Cleared existing data.")

    # Seed users
    inserted_ids = []
    print(f"\nCreating {len(SAMPLE_USERS)} users...")
    for u in SAMPLE_USERS:
        password = u.pop("password")
        u["password_hash"] = _hash_password(password)
        result = await db.users.insert_one(u)
        inserted_ids.append(result.inserted_id)
        print(f"  Created: {u['name']} ({u['email']})")

    # Seed quests
    print("\nCreating sample quests...")
    quests = [
        {
            "initiator_id": inserted_ids[0],
            "receiver_id":  inserted_ids[1],
            "initiator_teaches": "Python",
            "receiver_teaches":  "UI/UX Design",
            "status": "COMPLETED",
            "time_slots": ["Monday 14:00-15:00"],
            "session_notes": "Great session! Covered Python basics and OOP.",
        },
        {
            "initiator_id": inserted_ids[2],
            "receiver_id":  inserted_ids[0],
            "initiator_teaches": "Machine Learning",
            "receiver_teaches":  "Python",
            "status": "ACCEPTED",
            "time_slots": ["Wednesday 10:00-11:00"],
            "session_notes": None,
        },
        {
            "initiator_id": inserted_ids[4],
            "receiver_id":  inserted_ids[3],
            "initiator_teaches": "JavaScript",
            "receiver_teaches":  "Data Analysis",
            "status": "PENDING",
            "time_slots": ["Thursday 10:00-11:00"],
            "session_notes": None,
        },
    ]
    for q in quests:
        await db.quests.insert_one(q)
        print(f"  Quest: {q['initiator_teaches']} <-> {q['receiver_teaches']} [{q['status']}]")

    # Seed reviews
    print("\nCreating sample reviews...")
    reviews = [
        {
            "reviewer_id": inserted_ids[1],
            "reviewed_id": inserted_ids[0],
            "rating": 5,
            "comment": "Priya is an amazing Python teacher! Very patient.",
        },
        {
            "reviewer_id": inserted_ids[0],
            "reviewed_id": inserted_ids[1],
            "rating": 5,
            "comment": "Arjun's UI/UX skills are incredible. Learned Figma fast!",
        },
    ]
    for r in reviews:
        await db.reviews.insert_one(r)
        print(f"  Review: {r['rating']} stars")

    print("\n" + "="*40)
    print("DATABASE SEEDING COMPLETE!")
    print("="*40)
    print("\nTest login credentials:")
    print("  Email:    priya@example.com")
    print("  Password: password123")
    print("\nStart server with:")
    print('  venv\\Scripts\\uvicorn app.main:app --reload --port 8000\n')


if __name__ == "__main__":
    asyncio.run(seed())
