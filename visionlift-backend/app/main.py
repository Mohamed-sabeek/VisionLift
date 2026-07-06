import logging
import asyncio
import json
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.config import APP_NAME, VERSION, DESCRIPTION, ALLOWED_ORIGINS, WEBSOCKET_HEARTBEAT, LOG_LEVEL
from app.websocket.manager import manager
from app.services.vision_service import vision_service
from app.services.elevator_service import elevator_service
from app.routes import health

logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO), format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle events to securely spin up and tear down Vision resources."""
    logger.info("Server Started")
    elevator_service.start()
    vision_service.start()
    yield
    vision_service.stop()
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
    return {"message": "VisionLift Backend Running"}


@app.get("/status")
async def get_status():
    """Returns the current real-time state of the AI pipeline."""
    return vision_service.latest_state


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time frontend integration."""
    await manager.connect(websocket)
    try:
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=float(WEBSOCKET_HEARTBEAT))
                # Future handling of ping, settings, calibration
                try:
                    parsed = json.loads(data)
                    if parsed.get("type") == "heartbeat" or parsed.get("type") == "ping":
                        logger.info("Heartbeat Received")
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
