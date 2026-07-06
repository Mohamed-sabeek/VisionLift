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

# WebSocket Settings
WEBSOCKET_HEARTBEAT = int(os.getenv("WEBSOCKET_HEARTBEAT", 20))
