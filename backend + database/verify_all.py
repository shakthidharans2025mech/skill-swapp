import asyncio
from fastapi.testclient import TestClient
from app.main import app

def main():
    client = TestClient(app)

    # 1. Health check
    res = client.get("/api/health")
    assert res.status_code == 200, res.text
    print("[PASS] 1. Health check:", res.json())

    # 2. Login as Shakthi Dharan (MECH)
    login_res = client.post("/api/auth/login", data={"username": "shakthidharan.s.2025.mech@rajalakshmi.edu.in", "password": "password123"})
    assert login_res.status_code == 200, login_res.text
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("[PASS] 2. Login successful as Shakthi Dharan!")

    # 3. Check /auth/me - Verify MECH department
    me_res = client.get("/api/auth/me", headers=headers)
    assert me_res.status_code == 200, me_res.text
    me = me_res.json()
    dept = me.get("department")
    print(f"[PASS] 3. Current user name: {me.get('name')} | Department: {dept} | Slots count: {len(me.get('availability', []))}")
    assert dept == "MECH", f"Expected MECH, got {dept}"
    assert len(me.get("availability", [])) >= 1, "Expected availability slots"

    # 4. Get all users
    users_res = client.get("/api/users/", headers=headers)
    assert users_res.status_code == 200
    users = users_res.json()
    print(f"[PASS] 4. Total registered students: {len(users)}")
    for u in users:
        slots_str = ", ".join([f"{s['day']} ({s['start_time']}-{s['end_time']})" for s in u.get("availability", [])])
        print(f"   - {u.get('name'):<18} | Dept: {u.get('department'):<5} | Rating: {u.get('rating'):.1f} | Slots: {slots_str}")

    # 5. Get quests
    quests_res = client.get("/api/quests/my", headers=headers)
    assert quests_res.status_code == 200
    my_quests = quests_res.json()
    print(f"[PASS] 5. My Quests / Sessions count: {len(my_quests)}")

    # 6. Test Review API - Create review for Vishwa
    vishwa = next(u for u in users if u["email"] == "vissl@gmail.com")
    rev_payload = {
        "reviewed_id": str(vishwa["_id"]),
        "rating": 5,
        "comment": "Awesome React & Full Stack explanations!"
    }
    rev_res = client.post("/api/reviews/", json=rev_payload, headers=headers)
    assert rev_res.status_code in [200, 201], rev_res.text
    print(f"[PASS] 6. Created Review for {vishwa['name']}: {rev_res.json().get('comment')}")

    # 7. Check my reviews
    my_rev_res = client.get("/api/reviews/my", headers=headers)
    assert my_rev_res.status_code == 200
    print(f"[PASS] 7. Total reviews for user: {len(my_rev_res.json())}")

    # 8. Check Leaderboard
    lb_res = client.get("/api/leaderboard/", headers=headers)
    assert lb_res.status_code == 200
    lb = lb_res.json()
    print(f"[PASS] 8. Leaderboard top student: {lb[0]['name']} ({lb[0]['xp']} XP)")

    print("\n=======================================================")
    print(" >>> ALL 8 VERIFICATION CHECKS PASSED SUCCESSFULLY! <<< ")
    print("=======================================================")

if __name__ == "__main__":
    main()
