"""
Vision Service module for VisionLift Backend.
Runs the AI pipeline asynchronously in a background thread and streams verified intents via WebSocket.
"""

import asyncio
import time
import logging
import threading
import cv2
import traceback
import base64

from app.ai.camera import Camera
from app.ai.hand_detector import HandDetector
from app.ai.gesture_classifier import GestureClassifier
from app.ai.intent_verifier import IntentVerifier
from app.websocket.manager import manager
from app.services.elevator_service import elevator_service

logger = logging.getLogger(__name__)


class VisionService:
    """Background service running the AI Pipeline continuously."""
    
    def __init__(self):
        self.camera = Camera()
        self.detector = HandDetector()
        self.classifier = GestureClassifier()
        self.verifier = IntentVerifier()
        
        self.is_running = False
        self._thread = None
        
        self.current_fps = 0
        self.last_status_time = 0.0
        self.last_frame_time = 0.0
        
        # Public state exposed to HTTP routes
        self.latest_state = {
            "camera": "disconnected",
            "hand_detected": False,
            "gesture": "NONE",
            "confidence": 0.0,
            "current_floor": self.verifier.elevator_state["current_floor"],
            "door": self.verifier.elevator_state["door"],
            "ai": "stopped"
        }

    def start(self):
        """Starts the Vision Service asynchronously."""
        if self.is_running:
            return
            
        self.is_running = True
        try:
            self.main_loop = asyncio.get_running_loop()
        except RuntimeError:
            self.main_loop = None
            logger.warning("No running asyncio loop found for VisionService.")
            
        try:
            self.camera.start()
            self.latest_state["camera"] = "connected"
            self.latest_state["ai"] = "running"
            logger.info("Vision Service Started")
        except Exception as e:
            logger.error(f"Failed to start camera: {e}")
            self.latest_state["camera"] = "error"
            
        self._thread = threading.Thread(target=self._run_pipeline, daemon=True)
        self._thread.start()

    def stop(self):
        """Stops the Vision Service safely."""
        self.is_running = False
        if self._thread:
            self._thread.join(timeout=2.0)
        self.camera.stop()
        if hasattr(self.detector, 'hands') and self.detector.hands:
            self.detector.hands.close()
        self.latest_state["camera"] = "disconnected"
        self.latest_state["ai"] = "stopped"
        logger.info("Vision Service Stopped")

    def _run_pipeline(self):
        """Main AI loop running in a dedicated background thread."""
        prev_time = time.time()
        
        while self.is_running:
            try:
                if not self.camera.is_open():
                    time.sleep(1)
                    continue
                    
                success, frame = self.camera.read()
                if not success or frame is None:
                    logger.warning("Camera disconnected or frame missing")
                    self.latest_state["camera"] = "disconnected"
                    try:
                        if self.main_loop:
                            asyncio.run_coroutine_threadsafe(manager.broadcast({
                                "type": "system_error",
                                "message": "Camera Disconnected"
                            }), self.main_loop)
                    except Exception as e:
                        logger.exception("WebSocket broadcast failed for system error")
                    time.sleep(1)
                    continue
                    
                self.latest_state["camera"] = "connected"
                
                # Sync real elevator state to IntentVerifier validation logic
                self.verifier.elevator_state["current_floor"] = elevator_service.current_floor
                self.verifier.elevator_state["moving"] = elevator_service.moving
                self.verifier.elevator_state["door"] = elevator_service.door.value.lower()
                
                # AI Pipeline Step 1: Detect Hand
                processed_frame, landmarks, handedness = self.detector.detect(frame)
                self.latest_state["hand_detected"] = bool(landmarks)
                
                # Encode frame for MJPEG streaming
                if processed_frame is not None:
                    current_time = time.time()
                    if current_time - self.last_frame_time >= (1.0 / 15.0):
                        self.last_frame_time = current_time
                        try:
                            ret, buffer = cv2.imencode('.jpg', processed_frame)
                            if ret:
                                if len(buffer) > 153600:
                                    resized = cv2.resize(processed_frame, (640, 360))
                                    ret, buffer = cv2.imencode('.jpg', resized, [int(cv2.IMWRITE_JPEG_QUALITY), 60])
                                
                                if ret:
                                    self.latest_frame_jpeg = buffer.tobytes()
                                    
                                    # Broadcast frame to frontend
                                    b64_frame = base64.b64encode(self.latest_frame_jpeg).decode('utf-8')
                                    frame_msg = {
                                        "type": "camera_frame",
                                        "frame": b64_frame
                                    }
                                    try:
                                        if self.main_loop:
                                            asyncio.run_coroutine_threadsafe(manager.broadcast(frame_msg), self.main_loop)
                                        # Skipping logger.debug("Frame Broadcast") to avoid spam if threaded
                                    except Exception as e:
                                        logger.exception("WebSocket broadcast failed for frame")
                                else:
                                    logger.error("Frame encoding failed: imencode returned False after resize")
                            else:
                                logger.error("Frame encoding failed: imencode returned False")
                        except Exception as e:
                            logger.exception("Frame encoding failed")
                
                if landmarks:
                    # AI Pipeline Step 2: Classify Gesture
                    prediction = self.classifier.classify(landmarks, handedness)
                    self.latest_state["gesture"] = prediction.gesture
                    self.latest_state["confidence"] = prediction.confidence
                    
                    # AI Pipeline Step 3: Verify Intent
                    verification = self.verifier.verify(prediction)
                    
                    # Sync Internal Elevator State
                    self.latest_state["current_floor"] = self.verifier.elevator_state["current_floor"]
                    self.latest_state["door"] = self.verifier.elevator_state["door"]
                    
                    if verification.approved:
                        logger.info(f"Broadcast Sent (Command Approved): {verification.command}")
                        cmd_msg = {
                            "type": "gesture_command",
                            "gesture": prediction.gesture,
                            "command": verification.command,
                            "confidence": prediction.confidence,
                            "status": "approved",
                            "current_floor": self.verifier.elevator_state["current_floor"],
                            "timestamp": verification.timestamp
                        }
                        try:
                            if self.main_loop:
                                asyncio.run_coroutine_threadsafe(manager.broadcast(cmd_msg), self.main_loop)
                        except Exception as e:
                            logger.exception("WebSocket broadcast failed for gesture command")
                        
                        # Route to Virtual Elevator Engine
                        elevator_service.add_request(verification.command)
                else:
                    self.latest_state["gesture"] = "NONE"
                    self.latest_state["confidence"] = 0.0
    
                # Calculate actual FPS pipeline performance
                current_time = time.time()
                if current_time > prev_time:
                    self.current_fps = int(1 / (current_time - prev_time))
                prev_time = current_time
    
                # Status Broadcast every 0.2 seconds (5 Hz)
                if current_time - self.last_status_time >= 0.2:
                    self.last_status_time = current_time
                    status_msg = {
                        "type": "system_status",
                        "camera": self.latest_state["camera"],
                        "hand_detected": self.latest_state["hand_detected"],
                        "gesture": self.latest_state["gesture"],
                        "fps": self.current_fps,
                        "ai": self.latest_state["ai"]
                    }
                    try:
                        if self.main_loop:
                            asyncio.run_coroutine_threadsafe(manager.broadcast(status_msg), self.main_loop)
                    except Exception as e:
                        logger.exception("WebSocket broadcast failed for status")
                        
                logger.debug("Vision frame processed")
            except Exception as e:
                logger.error(f"Recovered from pipeline error: {e}\n{traceback.format_exc()}")
                time.sleep(0.1)

vision_service = VisionService()
