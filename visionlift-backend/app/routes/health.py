import time
from fastapi import APIRouter
from app.config import VERSION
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
        "websocket_clients": len(manager.active_connections)
    }
