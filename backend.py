from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pymongo import MongoClient
from datetime import datetime
from typing import Optional

# MongoDB connexion
mongo = MongoClient("mongodb://localhost:27017/")
db = mongo["chirpstack"]
collection = db["ml_uplinks"]

# Authentification
API_TOKEN = "supersecrettoken123"
security = HTTPBearer()

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if credentials.credentials != API_TOKEN:
        raise HTTPException(status_code=401, detail="Unauthorized")

# App FastAPI
app = FastAPI(
    title="Parking API",
    description="API pour visualiser l'état des places de parking",
    version="1.0"
)

# CORS pour autoriser ton frontend Vue
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Endpoint principal
@app.get("/api/parking-spots", dependencies=[Depends(verify_token)])
def get_parking_spots(
    from_date: Optional[str] = Query(None, description="Date ISO from"),
    to_date: Optional[str] = Query(None, description="Date ISO to"),
    deviceName: Optional[str] = Query(None, description="Device name")
):
    query = {}
    if from_date:
        query.setdefault("timestamp", {})["$gte"] = datetime.fromisoformat(from_date)
    if to_date:
        query.setdefault("timestamp", {})["$lte"] = datetime.fromisoformat(to_date)
    if deviceName:
        query["deviceName"] = deviceName

    # Dernier event up pour chaque capteur
    up_pipeline = [
        {"$match": {**query, "event_type": "up"}},
        {"$sort": {"timestamp": -1}},
        {"$group": {"_id": "$deviceName", "latest_up": {"$first": "$$ROOT"}}}
    ]
    up_results = {r["_id"]: r["latest_up"] for r in collection.aggregate(up_pipeline)}

    # Dernier event status pour chaque capteur
    status_pipeline = [
        {"$match": {**query, "event_type": "status"}},
        {"$sort": {"timestamp": -1}},
        {"$group": {"_id": "$deviceName", "latest_status": {"$first": "$$ROOT"}}}
    ]
    status_results = {r["_id"]: r["latest_status"] for r in collection.aggregate(status_pipeline)}

    spots = []
    for device, up_doc in up_results.items():
        status_doc = status_results.get(device, {})
        adr = up_doc.get("adr")
        state = "occupied" if adr else "free"
        spots.append({
            "deviceName": device,
            "latitude": up_doc.get("latitude"),
            "longitude": up_doc.get("longitude"),
            "status": state,
            "adr": adr,
            "rssi": up_doc.get("rssi"),
            "snr": up_doc.get("snr"),
            "battery": status_doc.get("battery")  # Batterie depuis le dernier status
        })
    return spots

# Endpoint historique
@app.get("/api/parking-history", dependencies=[Depends(verify_token)])
def get_parking_history(deviceName: str):
    docs = list(collection.find({"deviceName": deviceName}).sort("timestamp", -1))
    history = []
    for doc in docs:
        adr = doc.get("adr")
        status = "occupied" if adr == 1 else "free"
        history.append({
            "time": doc.get("time_local"),
            "status": status,
            "battery": doc.get("battery")
        })
    return history 