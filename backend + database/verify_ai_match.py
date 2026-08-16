from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)

# Login
login_res = client.post("/api/auth/login", data={"username": "shakthidharan.s.2025.mech@rajalakshmi.edu.in", "password": "password123"})
assert login_res.status_code == 200, f"Login failed: {login_res.text}"
token = login_res.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# Test batch-match
res1 = client.get("/api/ai/batch-match", headers=headers)
assert res1.status_code == 200, f"Batch match failed: {res1.text}"
results = res1.json().get("results", {})
print(f"[PASS] Batch AI match returned {len(results)} analyzed candidates")

# Test single explain-match
users = client.get("/api/users/", headers=headers).json()
target = next(u for u in users if u["email"] != "shakthi@example.com")
target_id = target["_id"]

res2 = client.get(f"/api/ai/explain-match/{target_id}", headers=headers)
assert res2.status_code == 200, f"Explain match failed: {res2.text}"
data = res2.json()
print(f"[PASS] Explain match for {target['name']}: Score = {data['score']}%".encode('ascii', 'replace').decode('ascii'))
print(f"       AI Explanation: {data['explanation'][:100]}...".encode('ascii', 'replace').decode('ascii'))

print("\n>>> ALL AI MATCHING ENDPOINTS VERIFIED SUCCESSFULLY! <<<")
