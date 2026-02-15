"""
Monitoring Service - Simulates university shuttle location tracking.
This service can go down, but other services should continue working.
"""

import os
import random
import time
from datetime import datetime
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

load_dotenv()

app = FastAPI(title="Monitoring Service", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simulated shuttle locations on campus
SHUTTLE_LOCATIONS = [
    {"name": "Main Gate", "lat": 37.7749, "lng": -122.4194, "building": "Entrance"},
    {"name": "Library", "lat": 37.7755, "lng": -122.4190, "building": "Library"},
    {"name": "Science Building", "lat": 37.7760, "lng": -122.4185, "building": "Science"},
    {"name": "Sports Complex", "lat": 37.7745, "lng": -122.4200, "building": "Sports"},
    {"name": "Student Center", "lat": 37.7750, "lng": -122.4180, "building": "Student Center"},
    {"name": "Engineering Hall", "lat": 37.7765, "lng": -122.4195, "building": "Engineering"},
    {"name": "Dormitory A", "lat": 37.7740, "lng": -122.4205, "building": "Residence"},
    {"name": "Dormitory B", "lat": 37.7743, "lng": -122.4210, "building": "Residence"},
    {"name": "Parking Lot 1", "lat": 37.7735, "lng": -122.4215, "building": "Parking"},
    {"name": "Cafeteria", "lat": 37.7758, "lng": -122.4183, "building": "Dining"},
]

# Simulated service health status
SERVICE_HEALTH = {
    "auth-service": {"status": "healthy", "response_time": 45},
    "booking-service": {"status": "healthy", "response_time": 32},
    "learning-service": {"status": "healthy", "response_time": 38},
    "marketplace-service": {"status": "healthy", "response_time": 41},
    "notification-service": {"status": "healthy", "response_time": 28},
}

# Simulate service being down sometimes (configurable via env)
SERVICE_DOWN_PROBABILITY = float(os.getenv("SERVICE_DOWN_PROBABILITY", "0.0"))  # 0-1, 0.1 = 10% chance


class ShuttleLocation(BaseModel):
    shuttle_id: int
    location_name: str
    latitude: float
    longitude: float
    building: str
    timestamp: str
    status: str


class ServiceHealth(BaseModel):
    service_name: str
    status: str
    response_time_ms: Optional[int] = None
    last_check: str


class HealthResponse(BaseModel):
    monitoring_service: str
    status: str
    services: list[ServiceHealth]
    shuttle_count: int


@app.get("/")
def root():
    """Health check endpoint"""
    return {"service": "monitoring-service", "status": "running", "version": "1.0.0"}


@app.get("/health")
def health_check():
    """Detailed health check"""
    return {
        "service": "monitoring-service",
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "uptime": "operational"
    }


@app.get("/shuttle/{shuttle_id}", response_model=ShuttleLocation)
def get_shuttle_location(shuttle_id: int):
    """Get current location of a specific shuttle"""
    if shuttle_id < 1 or shuttle_id > 5:
        raise HTTPException(status_code=404, detail=f"Shuttle {shuttle_id} not found")
    
    # Randomly select a location for the shuttle
    location = random.choice(SHUTTLE_LOCATIONS)
    
    # Simulate occasional delays or failures
    if random.random() < SERVICE_DOWN_PROBABILITY:
        raise HTTPException(
            status_code=503,
            detail="Shuttle tracking temporarily unavailable"
        )
    
    return ShuttleLocation(
        shuttle_id=shuttle_id,
        location_name=location["name"],
        latitude=location["lat"] + random.uniform(-0.001, 0.001),  # Add small random offset
        longitude=location["lng"] + random.uniform(-0.001, 0.001),
        building=location["building"],
        timestamp=datetime.utcnow().isoformat(),
        status="in_transit" if random.random() > 0.7 else "stopped"
    )


@app.get("/shuttles")
def get_all_shuttles():
    """Get locations of all shuttles"""
    shuttles = []
    for i in range(1, 6):  # 5 shuttles
        try:
            location = random.choice(SHUTTLE_LOCATIONS)
            shuttles.append({
                "shuttle_id": i,
                "location_name": location["name"],
                "latitude": location["lat"] + random.uniform(-0.001, 0.001),
                "longitude": location["lng"] + random.uniform(-0.001, 0.001),
                "building": location["building"],
                "timestamp": datetime.utcnow().isoformat(),
                "status": "in_transit" if random.random() > 0.7 else "stopped"
            })
        except:
            # If one shuttle fails, continue with others
            pass
    
    return {"shuttles": shuttles, "count": len(shuttles)}


@app.get("/services/health", response_model=HealthResponse)
def get_services_health():
    """Get health status of all services"""
    # Simulate occasional service failures
    health_statuses = []
    for service_name, health in SERVICE_HEALTH.items():
        # Randomly simulate service being down
        if random.random() < SERVICE_DOWN_PROBABILITY:
            status_info = {"status": "down", "response_time_ms": None}
        else:
            # Add some variance to response times
            base_time = health["response_time"]
            response_time = base_time + random.randint(-10, 20)
            status_info = {
                "status": health["status"],
                "response_time_ms": max(0, response_time)
            }
        
        health_statuses.append(ServiceHealth(
            service_name=service_name,
            status=status_info["status"],
            response_time_ms=status_info["response_time_ms"],
            last_check=datetime.utcnow().isoformat()
        ))
    
    return HealthResponse(
        monitoring_service="monitoring-service",
        status="healthy",
        services=health_statuses,
        shuttle_count=5
    )


@app.get("/location/random")
def get_random_shuttle():
    """Get a random shuttle location (for monitoring dashboard)"""
    shuttle_id = random.randint(1, 5)
    location = random.choice(SHUTTLE_LOCATIONS)
    
    # This endpoint can fail to simulate service being down
    if random.random() < SERVICE_DOWN_PROBABILITY:
        raise HTTPException(
            status_code=503,
            detail="Monitoring service temporarily unavailable"
        )
    
    return {
        "shuttle_id": shuttle_id,
        "location_name": location["name"],
        "latitude": location["lat"] + random.uniform(-0.001, 0.001),
        "longitude": location["lng"] + random.uniform(-0.001, 0.001),
        "building": location["building"],
        "timestamp": datetime.utcnow().isoformat(),
        "status": "operational"
    }


@app.on_event("startup")
def on_startup():
    """Initialize monitoring service"""
    print("Monitoring service started")
    print(f"Service down probability: {SERVICE_DOWN_PROBABILITY * 100}%")
    print("Shuttle locations initialized:", len(SHUTTLE_LOCATIONS))

