# VisionLift

VisionLift is a real-time elevator control prototype that uses hand gesture recognition via webcam. It is designed as an academic-grade project featuring an AI-driven backend and a responsive, animated frontend, communicating seamlessly over WebSockets.

## 🌟 Features

- **Real-Time Gesture Recognition**: Uses MediaPipe and OpenCV to accurately detect and interpret hand gestures.
- **WebSocket Integration**: Low-latency, bi-directional communication between the frontend dashboard and AI backend.
- **Dynamic UI**: A premium, animated frontend built with React and Framer Motion, providing real-time feedback on AI processing and elevator telemetry.
- **Camera Fallback**: Robust error handling for cloud/production environments where local webcams might be unavailable.
- **Responsive Dashboard**: Displays real-time elevator telemetry, AI processing status, and a history of gesture commands.

## 🚀 Technology Stack

### Backend
- **Python 3.10+**
- **FastAPI**: High-performance API and WebSocket server.
- **OpenCV & MediaPipe**: Core computer vision and gesture recognition algorithms.
- **Uvicorn**: ASGI web server implementation.

### Frontend
- **React**: Component-based UI library.
- **Vite**: Next-generation frontend tooling.
- **Framer Motion**: Powerful animation library for dynamic UI interactions.

## 📦 Project Structure

```
VisionLift/
├── frontend/               # React + Vite frontend application
├── visionlift-backend/     # FastAPI Python backend application
└── README.md
```

## 🛠️ Getting Started

### Prerequisites

- Node.js (v18 or higher)
- Python 3.10+
- A working webcam

### 1. Setting up the Backend

Navigate to the backend directory, create a virtual environment, and install dependencies:

```bash
cd visionlift-backend
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate
pip install -r requirements.txt
```

Run the backend server:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Setting up the Frontend

Navigate to the frontend directory, install dependencies, and start the development server:

```bash
cd frontend
npm install
npm run dev
```

The frontend will typically be accessible at `http://localhost:5173`. Ensure the backend is running so the WebSocket connection can be established.

## 🧠 Usage

1. Open the frontend application in your browser.
2. Grant the application permission to access your webcam (if handled on the frontend) or ensure the backend has access to a local camera feed.
3. Perform the supported hand gestures in front of the camera.
4. The backend will process the frames, recognize the gesture, and broadcast the command via WebSockets to the frontend.
5. The frontend UI will update in real-time, displaying the recognized gesture and simulating the elevator's movement.

## 📝 License

This project is open-source and available under the MIT License.
