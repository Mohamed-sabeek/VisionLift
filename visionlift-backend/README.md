# VisionLift Backend

VisionLift is an AI-powered touchless elevator control system that utilizes real-time hand gesture recognition to issue floor commands safely and intuitively. The backend drives the computer vision pipeline, verifies gestures using time-based stability rules, orchestrates the state of a virtual elevator, and synchronizes with the frontend over WebSockets.

## Project Structure

```text
visionlift-backend/
├── app/
│   ├── ai/                 # MediaPipe models, Hand tracking, Camera, Intent verification
│   ├── routes/             # FastAPI HTTP routes (e.g., /health, /status)
│   ├── services/           # Background threads for AI Pipeline and Elevator State Machine
│   ├── websocket/          # Real-time connection management
│   ├── config.py           # Centralized environment configurations
│   └── main.py             # FastAPI entrypoint and lifespan orchestration
├── .env.example            # Sample environment variables
├── .gitignore              # Ignored files
├── requirements.txt        # Pinned production dependencies
├── README.md               # Documentation
└── run.py                  # Local development startup script
```

## Installation

Ensure you have Python 3.9+ installed.

1.  **Clone the repository and enter the backend directory.**
2.  **Create a virtual environment:**
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows use: venv\Scripts\activate
    ```
3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

## Environment Variables

Copy `.env.example` to a new `.env` file and configure it as needed:

```bash
cp .env.example .env
```

*   `HOST` (Default: 0.0.0.0)
*   `PORT` (Default: 8000)
*   `DEBUG` (Default: True) - Enables high-frequency WebSocket and OpenCV logs.
*   `LOG_LEVEL` (Default: INFO) - Set to DEBUG, INFO, WARNING, or ERROR.
*   `ALLOWED_ORIGINS` - Comma-separated list of permitted CORS domains (e.g., `http://localhost:5173`).
*   `CAMERA_INDEX` (Default: 0) - Change this if you have multiple webcams.
*   `GESTURE_STABILITY_TIME` (Default: 0.8) - Seconds a gesture must be held to register.

## Run Locally (Development Mode)

During local development, the backend automatically utilizes your laptop webcam to run the AI gesture tracking pipeline.

```bash
python run.py
```

The application will start with live reloading enabled.

## Deploy to Render (Production Mode)

The backend is fully designed for cloud deployment. If deployed to a server without a webcam (like Render), it will automatically fall back to "Camera Unavailable" mode while keeping the WebSocket API, FastAPI endpoints, and Elevator logic fully operational.

**Render Settings:**
*   **Build Command:** `pip install -r requirements.txt`
*   **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

Make sure to add your `ALLOWED_ORIGINS` to the Render Environment Variables to allow your hosted frontend to connect.

## API Endpoints

### HTTP GET
*   `/` - Simple verification that the backend is running.
*   `/health` - Returns the server status, version, uptime, and connected clients.
*   `/status` - Returns the raw JSON state of the AI sub-modules (Camera, Hand Detected, Current Gesture, etc.).

### WebSockets
*   `/ws` - Full-duplex connection for streaming `camera_frame`, `system_status`, `elevator_state`, and receiving user events.

## Troubleshooting

*   **No Camera Detected:** The backend will continue to run, but AI recognition will halt. Check `/status` or the frontend AI Activity Log for details. Ensure `CAMERA_INDEX` in `.env` matches your hardware.
*   **Cross-Origin (CORS) Blocks:** Make sure your frontend URL (e.g., `https://myfrontend.vercel.app`) is included in the `ALLOWED_ORIGINS` environment variable without trailing slashes.
*   **High CPU Usage:** The MediaPipe processing runs natively on the CPU. If performance is sluggish, try lowering `TARGET_FPS` or `FRAME_WIDTH`/`FRAME_HEIGHT` in the `.env` file.
