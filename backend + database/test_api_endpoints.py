import urllib.request
import urllib.parse
import json
import sys

BASE_URL = "http://127.0.0.1:8000"

def run_tests():
    print("=" * 60)
    print("      SkillSwap API & Backend Comprehensive Test")
    print("=" * 60)

    # 1. Test Health Endpoint
    print("\n[1] Testing GET /api/health ...")
    req = urllib.request.Request(f"{BASE_URL}/api/health")
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode())
        print("  -> Status:", resp.status)
        print("  -> Response:", data)
        assert data.get("status") == "ok", "Health check failed"

    # 2. Test Signup
    test_email = f"testuser_{int(__import__('time').time())}@example.com"
    print(f"\n[2] Testing POST /api/auth/signup (Email: {test_email}) ...")
    user_payload = {
        "name": "Alex Smith",
        "email": test_email,
        "password": "Password123!",
        "department": "Computer Science",
        "year": 3,
        "bio": "Full stack enthusiast",
        "skills_teach": [{"skill_name": "Python", "level": 4}],
        "skills_learn": [{"skill_name": "UI/UX", "level": 2}],
        "availability": [{"day": "Monday", "start_time": "10:00", "end_time": "12:00"}]
    }
    req = urllib.request.Request(
        f"{BASE_URL}/api/auth/signup",
        data=json.dumps(user_payload).encode(),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as resp:
        signup_data = json.loads(resp.read().decode())
        user_id = signup_data.get("_id")
        print("  -> Status:", resp.status)
        print("  -> Created User ID:", user_id)
        print("  -> Created User Name:", signup_data.get("name"))

    # 3. Test Login
    print("\n[3] Testing POST /api/auth/login ...")
    login_form = urllib.parse.urlencode({
        "username": test_email,
        "password": "Password123!"
    }).encode()
    req = urllib.request.Request(
        f"{BASE_URL}/api/auth/login",
        data=login_form,
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    with urllib.request.urlopen(req) as resp:
        login_data = json.loads(resp.read().decode())
        access_token = login_data.get("access_token")
        print("  -> Status:", resp.status)
        print("  -> Token Type:", login_data.get("token_type"))
        print("  -> Token Received:", bool(access_token))
        assert access_token, "No access token received"

    auth_headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    # 4. Test Authenticated /api/auth/me
    print("\n[4] Testing GET /api/auth/me ...")
    req = urllib.request.Request(f"{BASE_URL}/api/auth/me", headers=auth_headers)
    with urllib.request.urlopen(req) as resp:
        me_data = json.loads(resp.read().decode())
        print("  -> Status:", resp.status)
        print("  -> Logged in as:", me_data.get("email"))
        assert me_data.get("email") == test_email

    # 5. Test Users List
    print("\n[5] Testing GET /api/users ...")
    req = urllib.request.Request(f"{BASE_URL}/api/users", headers=auth_headers)
    with urllib.request.urlopen(req) as resp:
        users = json.loads(resp.read().decode())
        print("  -> Status:", resp.status)
        print("  -> Total users found:", len(users))

    # 6. Test Leaderboard
    print("\n[6] Testing GET /api/leaderboard ...")
    req = urllib.request.Request(f"{BASE_URL}/api/leaderboard", headers=auth_headers)
    with urllib.request.urlopen(req) as resp:
        lb = json.loads(resp.read().decode())
        print("  -> Status:", resp.status)
        print("  -> Leaderboard entries:", len(lb))

    # 7. Test Quest Creation & My Quests
    print("\n[7] Testing Quests API ...")
    quest_payload = {
        "receiver_id": user_id,
        "initiator_teaches": "Python",
        "receiver_teaches": "UI/UX",
        "time_slots": ["Monday 10:00-11:00"]
    }
    req = urllib.request.Request(
        f"{BASE_URL}/api/quests",
        data=json.dumps(quest_payload).encode(),
        headers=auth_headers
    )
    with urllib.request.urlopen(req) as resp:
        quest = json.loads(resp.read().decode())
        quest_id = quest.get("_id")
        print("  -> POST /api/quests Status:", resp.status)
        print("  -> Created Quest ID:", quest_id)

    req = urllib.request.Request(f"{BASE_URL}/api/quests/my", headers=auth_headers)
    with urllib.request.urlopen(req) as resp:
        my_quests = json.loads(resp.read().decode())
        print("  -> GET /api/quests/my Status:", resp.status)
        print("  -> My Quests count:", len(my_quests))

    # 8. Test AI Endpoints
    print("\n[8] Testing AI Endpoints ...")
    req = urllib.request.Request(
        f"{BASE_URL}/api/ai/career",
        data=json.dumps({"career_target": "Full Stack Developer"}).encode(),
        headers=auth_headers
    )
    with urllib.request.urlopen(req) as resp:
        ai_resp = json.loads(resp.read().decode())
        print("  -> POST /api/ai/career Status:", resp.status)
        print("  -> AI Response preview:", str(ai_resp.get("roadmap", ""))[:80] + "...")

    print("\n" + "=" * 60)
    print("       ALL API & BACKEND TESTS PASSED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    try:
        run_tests()
    except Exception as e:
        print("\n[ERROR] Test failed with error:", e)
        sys.exit(1)
