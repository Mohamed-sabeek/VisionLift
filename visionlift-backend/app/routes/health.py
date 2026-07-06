import time
from fastapi import APIRouter
from app.config import VERSION
from app.services.vision_service import vision_service
from app.websocket.manager import manager

router = APIRouter()
startup_time = time.time()

@router.get("/health")
async def health_check():
    """Health check endpoint reflecting live subsystem status."""
    return {
        "status": "running",
        "version": VERSION,
        "uptime": time.time() - startup_time,
        "camera": vision_service.latest_state["camera"],
        "ai": vision_service.latest_state["ai"],
        "websocket_clients": len(manager.active_connections)
    }
