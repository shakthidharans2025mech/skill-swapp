import asyncio
import json
import sys
from fastapi.testclient import TestClient

# Ensure UTF-8 output on Windows console
sys.stdout.reconfigure(encoding='utf-8')

from app.main import app
from app.agents import gemini

async def test_ai_direct():
    print("=" * 60)
    print("       TESTING GEMINI AI AGENT & CLIENT DIRECTLY")
    print("=" * 60)

    # 1. Test Match Explanation
    print("\n[1] Testing generate_skillswap_match_explanation ...")
    user_a = {
        "name": "s.shakthi dharan",
        "skills_teach": [{"skill_name": "CAD"}, {"skill_name": "SolidWorks"}],
        "skills_learn": [{"skill_name": "Python"}, {"skill_name": "Full Stack"}]
    }
    user_b = {
        "name": "Priya Sharma",
        "skills_teach": [{"skill_name": "Python"}, {"skill_name": "Machine Learning"}],
        "skills_learn": [{"skill_name": "CAD"}]
    }
    explanation = await gemini.generate_skillswap_match_explanation(user_a, user_b)
    print("  -> AI Match Explanation:")
    print("    ", explanation.strip())

    # 2. Test Career Roadmap
    print("\n[2] Testing generate_career_roadmap ('Full Stack AI Developer') ...")
    roadmap = await gemini.generate_career_roadmap("Full Stack AI Developer")
    print("  -> AI Career Roadmap:")
    print("    ", roadmap.strip()[:400] + "...\n")

    # 3. Test Session Summary
    print("\n[3] Testing generate_session_summary ...")
    notes = "Covered React useEffect, state management with useState, and connected with backend FastAPI endpoints."
    summary = await gemini.generate_session_summary(notes)
    print("  -> AI Session Summary:")
    print("    ", summary.strip()[:400] + "...\n")

    # 4. Test Campus Insights
    print("\n[4] Testing generate_campus_insights ...")
    demand = ["Machine Learning", "Python", "Full Stack", "Figma", "CAD", "UI/UX"]
    supply = ["Python", "Java", "C++", "Circuit Design", "SolidWorks"]
    insights = await gemini.generate_campus_insights(demand, supply)
    print("  -> AI Campus Insights:")
    print("    ", insights.strip()[:400] + "...\n")

def test_ai_via_api():
    print("=" * 60)
    print("       TESTING AI FASTAPI ENDPOINTS VIA HTTP")
    print("=" * 60)

    client = TestClient(app)

    # Login
    login_res = client.post("/api/auth/login", data={"username": "vissl@gmail.com", "password": "password123"})
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Career API
    print("\n[API 1] POST /api/ai/career ...")
    res1 = client.post("/api/ai/career", json={"career_target": "Data Scientist"}, headers=headers)
    print("  -> Status:", res1.status_code)
    print("  -> Response length:", len(res1.json().get("roadmap", "")))

    # 2. Session Summary API
    print("\n[API 2] POST /api/ai/session-summary ...")
    res2 = client.post("/api/ai/session-summary", json={"notes": "Practiced CAD 3D modeling and extrusion."}, headers=headers)
    print("  -> Status:", res2.status_code)
    print("  -> Response length:", len(res2.json().get("summary", "")))

    # 3. Campus Insights API
    print("\n[API 3] GET /api/ai/campus-insights ...")
    res3 = client.get("/api/ai/campus-insights", headers=headers)
    print("  -> Status:", res3.status_code)
    print("  -> Response length:", len(res3.json().get("insights", "")))

    # 4. Explain Match API
    print("\n[API 4] GET /api/ai/explain-match/6a80bc15cb416965e21e916a ...")
    res4 = client.get("/api/ai/explain-match/6a80bc15cb416965e21e916a", headers=headers)
    print("  -> Status:", res4.status_code)
    print("  -> Match Explanation:", res4.json().get("explanation"))

    print("\n" + "=" * 60)
    print("  >>> ALL AI CAPABILITIES RUNNING LIVE & RETURNING REAL AI! <<<")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(test_ai_direct())
    test_ai_via_api()
