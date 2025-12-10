from fastapi import FastAPI, WebSocket, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from simulation import SimulationManager
import asyncio
import json

app = FastAPI()

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

sim_manager = SimulationManager()

@app.get("/")
def read_root():
    return {"status": "AML Portal Backend Running"}

@app.post("/api/start")
def start_simulation():
    sim_manager.start()
    return {"status": "started"}

@app.post("/api/stop")
def stop_simulation():
    sim_manager.stop()
    return {"status": "stopped"}

@app.get("/api/stats")
def get_stats():
    return sim_manager.get_stats()

@app.get("/api/users/{user_id}")
def get_user_details(user_id: str):
    user = sim_manager.get_flagged_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found in flagged list")
    return user

@app.get("/api/flagged")
def get_flagged_users():
    # Return list of flagged users
    return [
        {
            "user_id": u["user_id"],
            "country": u.get("country"),
            "amount": u.get("total_withdrawn"),
            "fraud_probability": u.get("fraud_probability"),
            "review_status": u.get("review_status")
        }
        for u in sim_manager.flagged_users.values()
    ]

@app.post("/api/review/{user_id}")
def review_user(user_id: str, action: str):
    # action: "approved" or "rejected"
    if action not in ["approved", "rejected"]:
        raise HTTPException(status_code=400, detail="Invalid action")
    
    success = sim_manager.review_user(user_id, action)
    if not success:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"status": "success", "new_state": action}

@app.websocket("/ws/transactions")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        async for tx in sim_manager.stream_transactions():
            await websocket.send_text(json.dumps(tx))
    except Exception as e:
        print(f"WebSocket error: {e}")
    # Don't explicitly close - let the context manager handle it
