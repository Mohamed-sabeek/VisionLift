"""
WebSocket manager for VisionLift real-time communication.
"""

import json
import logging
import asyncio
import time
import traceback
from typing import List
from fastapi import WebSocket
from app.config import DEBUG

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections and broadcasting."""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket):
        """Accepts a new client connection."""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"Client Connected. Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        """Removes a disconnected client."""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"Client Disconnected. Total: {len(self.active_connections)}")

    async def send_personal_message(self, message: str, websocket: WebSocket):
        """Sends a message to a single client."""
        await websocket.send_text(message)

    async def broadcast(self, message: dict):
        """Broadcasts a JSON message to all connected clients."""
        if not self.active_connections:
            return
            
        async with self.lock:
            message_str = json.dumps(message)
            payload_size = len(message_str.encode('utf-8'))
            msg_type = message.get("type", "unknown")
            client_count = len(self.active_connections)
            
            start_time = time.perf_counter()
            
            # Iterate over a copy to safely handle disconnections during broadcast
            for connection in list(self.active_connections):
                try:
                    await connection.send_text(message_str)
                except Exception as e:
                    logger.warning(f"Temporary send failure. Retrying... Error: {e}")
                    try:
                        await connection.send_text(message_str)
                    except Exception as retry_e:
                        logger.exception("Retry failed. Disconnecting client.")
                        self.disconnect(connection)
                        
            duration_ms = (time.perf_counter() - start_time) * 1000
            log_msg = f"Broadcast -> Type: {msg_type} | Size: {payload_size} bytes | Clients: {client_count} | Duration: {duration_ms:.2f} ms"
            
            if msg_type in ["camera_frame", "system_status", "elevator_state"]:
                logger.debug(log_msg)
            else:
                logger.info(log_msg)

manager = ConnectionManager()
