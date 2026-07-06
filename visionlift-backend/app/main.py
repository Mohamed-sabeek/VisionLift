import logging
import asyncio
import json
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.config import APP_NAME, VERSION, DESCRIPTION, ALLOWED_ORIGINS, WEBSOCKET_HEARTBEAT, LOG_LEVEL
from app.websocket.manager import manager
from app.services.elevator_service import elevator_service
from app.routes import health

logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO), format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle events to securely spin up and tear down resources."""
    logger.info("Server Started")
    elevator_service.start()
    yield
    elevator_service.stop()
    logger.info("Server Shutdown")


app = FastAPI(
    title=APP_NAME,
    description=DESCRIPTION,
    version=VERSION,
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)


@app.get("/")
async def root():
    """Root endpoint for checking backend status."""
    return {"message": "VisionLift Backend Running (Production Architecture)"}


@app.get("/status")
async def get_status():
    """Returns the current real-time state."""
    return {
        "status": "online",
        "elevator_moving": elevator_service.moving,
        "current_floor": elevator_service.current_floor
    }


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time frontend integration."""
    await manager.connect(websocket)
    try:
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=float(WEBSOCKET_HEARTBEAT))
                try:
                    parsed = json.loads(data)
                    msg_type = parsed.get("type")
                    if msg_type == "heartbeat" or msg_type == "ping":
                        logger.info("Heartbeat Received")
                    elif msg_type == "gesture_command":
                        cmd = parsed.get("command")
                        if cmd:
                            logger.info(f"Received verified gesture command from frontend: {cmd}")
                            await elevator_service.add_request(cmd)
                            
                            # Broadcast the command back so clients can update logs (optional but keeps frontend synced)
                            await manager.broadcast({
                                "type": "gesture_command",
                                "command": cmd,
                                "gesture": parsed.get("gesture"),
                                "confidence": parsed.get("confidence"),
                                "timestamp": parsed.get("timestamp") or datetime.now(timezone.utc).isoformat()
                            })
                except json.JSONDecodeError:
                    if data.strip().lower() == "ping":
                        logger.info("Heartbeat Received")
            except asyncio.TimeoutError:
                logger.info("Connection Timeout")
                heartbeat_msg = {
                    "type": "heartbeat",
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
                await websocket.send_json(heartbeat_msg)
                logger.info("Heartbeat Sent")

    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except ConnectionResetError:
        logger.warning("Connection Reset Error")
        manager.disconnect(websocket)
    except asyncio.CancelledError:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"Unexpected WebSocket Error: {e}")
        manager.disconnect(websocket)
