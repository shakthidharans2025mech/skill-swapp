import bcrypt
import json
import os

def _hash(pw: str) -> str:
    return bcrypt.hashpw(pw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

pw_hash = _hash("password123")

users = [
    {
        "_id": "6a80c075a6bd9da93529920d",
        "name": "Vishwa",
        "email": "vissl@gmail.com",
        "password_hash": pw_hash,
        "department": "CSE",
        "year": 2,
        "bio": "Computer Science student & Full Stack Developer. Passionate about React, Node.js, and peer learning.",
        "avatar": None,
        "skills_teach": [
            {"skill_name": "Full Stack", "level": 5},
            {"skill_name": "React", "level": 4},
            {"skill_name": "JavaScript", "level": 4},
            {"skill_name": "Python", "level": 4}
        ],
        "skills_learn": [
            {"skill_name": "CAD", "level": 2},
            {"skill_name": "UI/UX Design", "level": 2},
            {"skill_name": "Machine Learning", "level": 1}
        ],
        "availability": [
            {"day": "Tue, Thu", "start_time": "18:00", "end_time": "20:00"},
            {"day": "Sunday", "start_time": "14:00", "end_time": "17:00"}
        ],
        "xp": 680,
        "coins": 240,
        "level": 4,
        "level_title": "Adept",
        "reputation": 4.9,
        "rating": 4.9,
        "review_count": 8,
        "badges": ["First Quest", "Fast Responder", "Top Coder"]
    },
    {
        "_id": "6a80bc15cb416965e21e916a",
        "name": "s.shakthi dharan",
        "email": "shakthidharan.s.2025.mech@rajalakshmi.edu.in",
        "password_hash": pw_hash,
        "department": "MECH",
        "year": 2,
        "bio": "Mechanical Engineering student. Expert in 3D Modeling, CAD, SolidWorks & Engineering Graphics.",
        "avatar": None,
        "skills_teach": [
            {"skill_name": "CAD", "level": 5},
            {"skill_name": "SolidWorks", "level": 4},
            {"skill_name": "AutoCAD", "level": 4}
        ],
        "skills_learn": [
            {"skill_name": "Full Stack", "level": 2},
            {"skill_name": "Python", "level": 2},
            {"skill_name": "UI/UX Design", "level": 1}
        ],
        "availability": [
            {"day": "Mon, Wed, Fri", "start_time": "16:00", "end_time": "18:00"},
            {"day": "Saturday", "start_time": "10:00", "end_time": "13:00"}
        ],
        "xp": 540,
        "coins": 200,
        "level": 3,
        "level_title": "Apprentice",
        "reputation": 4.8,
        "rating": 4.8,
        "review_count": 6,
        "badges": ["First Quest", "CAD Master", "Mentor"]
    },
    {
        "_id": "6a80c0b5a6bd9da93529920e",
        "name": "Priya Sharma",
        "email": "priya@example.com",
        "password_hash": pw_hash,
        "department": "AIDS",
        "year": 3,
        "bio": "AI & Data Science student. I love teaching Machine Learning, Data Analytics, and Python.",
        "avatar": None,
        "skills_teach": [
            {"skill_name": "Python", "level": 5},
            {"skill_name": "Machine Learning", "level": 5},
            {"skill_name": "Data Science", "level": 4}
        ],
        "skills_learn": [
            {"skill_name": "Full Stack", "level": 2},
            {"skill_name": "React", "level": 2}
        ],
        "availability": [
            {"day": "Mon, Wed", "start_time": "14:00", "end_time": "16:00"},
            {"day": "Saturday", "start_time": "15:00", "end_time": "17:00"}
        ],
        "xp": 920,
        "coins": 340,
        "level": 5,
        "level_title": "Expert",
        "reputation": 5.0,
        "rating": 5.0,
        "review_count": 15,
        "badges": ["Top Mentor", "Streak 15", "First Quest", "AI Guru"]
    },
    {
        "_id": "6a80c0d1a6bd9da935299211",
        "name": "Arjun Patel",
        "email": "arjun@example.com",
        "password_hash": pw_hash,
        "department": "CSE",
        "year": 2,
        "bio": "UI/UX enthusiast, Figma pro and graphic designer. Looking to master full-stack web development.",
        "avatar": None,
        "skills_teach": [
            {"skill_name": "UI/UX Design", "level": 5},
            {"skill_name": "Figma", "level": 5},
            {"skill_name": "Graphic Design", "level": 4}
        ],
        "skills_learn": [
            {"skill_name": "Full Stack", "level": 2},
            {"skill_name": "React", "level": 2},
            {"skill_name": "Python", "level": 1}
        ],
        "availability": [
            {"day": "Tue, Thu", "start_time": "16:00", "end_time": "18:00"},
            {"day": "Sunday", "start_time": "10:00", "end_time": "12:00"}
        ],
        "xp": 480,
        "coins": 180,
        "level": 3,
        "level_title": "Apprentice",
        "reputation": 4.7,
        "rating": 4.7,
        "review_count": 7,
        "badges": ["Creative Mind", "First Quest"]
    },
    {
        "_id": "6a80c0e2a6bd9da935299212",
        "name": "Sneha Reddy",
        "email": "sneha@example.com",
        "password_hash": pw_hash,
        "department": "ECE",
        "year": 4,
        "bio": "Electronics & Embedded systems developer, IoT and C++ programmer. Excited about AI/ML.",
        "avatar": None,
        "skills_teach": [
            {"skill_name": "IoT", "level": 5},
            {"skill_name": "Arduino", "level": 5},
            {"skill_name": "C++", "level": 4},
            {"skill_name": "Circuit Design", "level": 4}
        ],
        "skills_learn": [
            {"skill_name": "Machine Learning", "level": 2},
            {"skill_name": "Python", "level": 2}
        ],
        "availability": [
            {"day": "Friday", "start_time": "15:00", "end_time": "18:00"},
            {"day": "Saturday", "start_time": "11:00", "end_time": "14:00"}
        ],
        "xp": 1200,
        "coins": 420,
        "level": 5,
        "level_title": "Expert",
        "reputation": 4.9,
        "rating": 5.0,
        "review_count": 24,
        "badges": ["Expert Mentor", "Streak 30", "Top Rated"]
    },
    {
        "_id": "6a80c0f3a6bd9da935299213",
        "name": "Kavya Nair",
        "email": "kavya@example.com",
        "password_hash": pw_hash,
        "department": "IT",
        "year": 3,
        "bio": "Information Technology student. Java, DSA and Database tutor. Looking to learn Figma & UI design.",
        "avatar": None,
        "skills_teach": [
            {"skill_name": "Java", "level": 5},
            {"skill_name": "DSA", "level": 4},
            {"skill_name": "SQL", "level": 4}
        ],
        "skills_learn": [
            {"skill_name": "UI/UX Design", "level": 2},
            {"skill_name": "Figma", "level": 2}
        ],
        "availability": [
            {"day": "Mon, Thu", "start_time": "17:00", "end_time": "19:00"},
            {"day": "Saturday", "start_time": "14:00", "end_time": "16:00"}
        ],
        "xp": 450,
        "coins": 170,
        "level": 3,
        "level_title": "Apprentice",
        "reputation": 4.6,
        "rating": 4.7,
        "review_count": 9,
        "badges": ["First Quest", "Problem Solver"]
    },
    {
        "_id": "6a80c104a6bd9da935299217",
        "name": "Dinesh Kumar",
        "email": "dinesh@example.com",
        "password_hash": pw_hash,
        "department": "EEE",
        "year": 3,
        "bio": "Electrical & Electronics enthusiast. Skilled in MATLAB, Power Systems, and Circuit Simulation.",
        "avatar": None,
        "skills_teach": [
            {"skill_name": "MATLAB", "level": 4},
            {"skill_name": "Circuit Design", "level": 4},
            {"skill_name": "Power Systems", "level": 4}
        ],
        "skills_learn": [
            {"skill_name": "Python", "level": 2},
            {"skill_name": "Arduino", "level": 2}
        ],
        "availability": [
            {"day": "Wed, Fri", "start_time": "15:00", "end_time": "17:00"},
            {"day": "Sunday", "start_time": "11:00", "end_time": "13:00"}
        ],
        "xp": 380,
        "coins": 140,
        "level": 3,
        "level_title": "Apprentice",
        "reputation": 4.5,
        "rating": 4.6,
        "review_count": 5,
        "badges": ["First Quest"]
    }
]

quests = [
    {
        "_id": "6a80c101a6bd9da935299214",
        "initiator_id": "6a80c075a6bd9da93529920d", # Vishwa
        "receiver_id": "6a80bc15cb416965e21e916a",  # s.shakthi dharan
        "initiator_teaches": "Full Stack",
        "receiver_teaches": "CAD",
        "status": "ACCEPTED",
        "time_slots": ["Mon, Wed 16:00-18:00"],
        "session_notes": "Covering AutoCAD fundamentals and 3D solid modeling in exchange for Web Architecture."
    },
    {
        "_id": "6a80c102a6bd9da935299215",
        "initiator_id": "6a80c0d1a6bd9da935299211", # Arjun
        "receiver_id": "6a80c075a6bd9da93529920d",  # Vishwa
        "initiator_teaches": "UI/UX Design",
        "receiver_teaches": "React",
        "status": "COMPLETED",
        "time_slots": ["Saturday 10:00-12:00"],
        "session_notes": "Exchange Figma component design systems for React state management."
    },
    {
        "_id": "6a80c103a6bd9da935299216",
        "initiator_id": "6a80bc15cb416965e21e916a", # s.shakthi dharan
        "receiver_id": "6a80c0b5a6bd9da93529920e",  # Priya Sharma
        "initiator_teaches": "CAD",
        "receiver_teaches": "Python",
        "status": "PENDING",
        "time_slots": ["Saturday 15:00-17:00"],
        "session_notes": "Python automation scripting session for mechanical engineering calculations."
    }
]

reviews = [
    {
        "_id": "6a80c201a6bd9da935299221",
        "quest_id": "6a80c102a6bd9da935299215",
        "reviewer_id": "6a80c0d1a6bd9da935299211", # Arjun
        "reviewed_id": "6a80c075a6bd9da93529920d", # Vishwa
        "rating": 5,
        "comment": "Vishwa gave a crystal clear explanation of React hooks and component lifecycle! Highly recommended.",
        "skill_name": "React",
        "created_at": "2026-08-15 14:30"
    },
    {
        "_id": "6a80c202a6bd9da935299222",
        "quest_id": "6a80c102a6bd9da935299215",
        "reviewer_id": "6a80c075a6bd9da93529920d", # Vishwa
        "reviewed_id": "6a80c0d1a6bd9da935299211", # Arjun
        "rating": 5,
        "comment": "Arjun is a Figma wizard! Showed me auto-layout and component design tokens in under an hour.",
        "skill_name": "UI/UX Design",
        "created_at": "2026-08-15 15:00"
    },
    {
        "_id": "6a80c203a6bd9da935299223",
        "quest_id": None,
        "reviewer_id": "6a80c0e2a6bd9da935299212", # Sneha
        "reviewed_id": "6a80c0b5a6bd9da93529920e", # Priya
        "rating": 5,
        "comment": "Priya's Machine Learning introduction with Scikit-learn was super practical and easy to follow.",
        "skill_name": "Machine Learning",
        "created_at": "2026-08-14 11:20"
    }
]

data = {
    "users": users,
    "quests": quests,
    "skills": [],
    "reviews": reviews
}

data_file = os.path.join(os.path.dirname(__file__), "skillswap_data.json")
with open(data_file, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)

print(f"[OK] Successfully initialized clean database with {len(users)} real student profiles, {len(quests)} quests, and {len(reviews)} reviews!")
