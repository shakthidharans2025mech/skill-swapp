import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.core.database import connect_to_mongo, close_mongo_connection
from app.core.config import settings

from app.api import auth, users, quests, ai, leaderboard, reviews

app = FastAPI(
    title="SkillSwap API",
    description="Backend API for SkillSwap - Gamified peer-to-peer skill exchange",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict to frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_db_client():
    await connect_to_mongo()

@app.on_event("shutdown")
async def shutdown_db_client():
    await close_mongo_connection()

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "message": "SkillSwap API is healthy"}

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(quests.router, prefix="/api/quests", tags=["quests"])
app.include_router(reviews.router, prefix="/api/reviews", tags=["reviews"])
app.include_router(ai.router, prefix="/api/ai", tags=["ai"])
app.include_router(leaderboard.router, prefix="/api/leaderboard", tags=["leaderboard"])

# Mount frontend static directory so navigating to http://localhost:8000/ serves the web app
frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend"))
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")

