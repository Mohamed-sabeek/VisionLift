"""
Configuration settings for VisionLift Backend.
"""

import os
from dotenv import load_dotenv

load_dotenv()

APP_NAME = "VisionLift Backend API"
DESCRIPTION = "Backend server for VisionLift AI Powered Touchless Elevator Control System."
VERSION = "1.0.0"

# Server Settings
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 8000))
DEBUG = os.getenv("DEBUG", "True").lower() in ("true", "1", "yes")
LOG_LEVEL = os.getenv("LOG_LEVEL", "DEBUG" if DEBUG else "INFO").upper()

# CORS Settings
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")

# Camera Settings
CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", 0))
FRAME_WIDTH = int(os.getenv("FRAME_WIDTH", 1280))
FRAME_HEIGHT = int(os.getenv("FRAME_HEIGHT", 720))
TARGET_FPS = int(os.getenv("TARGET_FPS", 30))
JPEG_QUALITY = int(os.getenv("JPEG_QUALITY", 60))

# AI Intent Verification Settings
GESTURE_STABILITY_TIME = float(os.getenv("GESTURE_STABILITY_TIME", 0.8))
COMMAND_COOLDOWN = float(os.getenv("COMMAND_COOLDOWN", 1.5))

# Gesture Recognition Settings
DEBUG_GESTURES = os.getenv("DEBUG_GESTURES", str(DEBUG)).lower() in ("true", "1", "yes")
OK_GESTURE_DISTANCE = float(os.getenv("OK_GESTURE_DISTANCE", 0.05))
FINGER_EXTENSION_THRESHOLD = float(os.getenv("FINGER_EXTENSION_THRESHOLD", 0.04))

# WebSocket Settings
WEBSOCKET_HEARTBEAT = int(os.getenv("WEBSOCKET_HEARTBEAT", 20))

# Future placeholders for:
# Mongo URL
# WebSocket settings
