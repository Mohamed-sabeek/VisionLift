# VisionLift - Commercial-Grade Touchless AI Elevator

VisionLift is a production-ready, touchless elevator control system that uses AI hand gesture recognition to securely route elevator commands. 

Designed for commercial deployment, it features a distributed architecture where heavy AI computer vision processing runs entirely on the user's client device via WebAssembly (WASM), while a highly responsive FastAPI backend manages the elevator queue, mechanical simulation, and WebSocket synchronization.

## 🌟 Key Features

- **Client-Side AI Inference**: Uses MediaPipe WASM in the browser to process video locally. Zero server-side webcams required, zero video bandwidth costs, and complete user privacy.
- **Instantaneous Queue Engine**: A robust, non-blocking Python state machine handles queue insertion in <100ms, immediately dispatching updates back to clients.
- **Commercial-Grade Interaction**: Recognizes continuous commands gracefully. Additional gestures can be continuously accepted and queued even while the elevator is physically moving.
- **Bi-Directional WebSockets**: Seamlessly synchronizes the virtual mechanical state (doors, velocity, queues) across all connected dashboards in real-time.
- **Premium Dynamic UI**: An enterprise-grade, responsive dashboard built with React and Framer Motion, featuring visual landmark debugging overlays and rich telemetry.

## 🚀 Architecture

1. **Browser (Client)**: Captures local webcam feed -> Runs MediaPipe Hand Landmarks via WASM -> Classifies gestures -> Verifies intent stability -> Sends lightweight JSON command via WebSocket.
2. **FastAPI (Server)**: Receives command -> Validates state -> Enqueues floor -> Broadcasts queue updates instantly -> Simulates mechanical elevator physics -> Broadcasts live telemetry (position, doors).

## 🛠️ Technology Stack

### Frontend (AI & UI)
- **React 18 & Vite**: Component-based UI library and next-gen build tooling.
- **MediaPipe Tasks Vision**: WASM-accelerated client-side hand tracking.
- **Framer Motion & TailwindCSS**: Smooth animations and premium commercial styling.

### Backend (State & Sockets)
- **FastAPI**: High-performance API and WebSocket server.
- **Python `asyncio`**: Non-blocking concurrency for the virtual hardware state machine.
- **Uvicorn**: ASGI web server implementation.

## 📦 Project Structure

```
VisionLift/
├── frontend/               # React UI & Client-Side AI Pipeline
├── visionlift-backend/     # FastAPI Queue Manager & Physics Engine
└── README.md
```

## 🚀 Getting Started

### Prerequisites
- Node.js (v18 or higher)
- Python 3.10+
- A modern browser with webcam access

### 1. Launch the Backend
Navigate to the backend directory, create a virtual environment, and install dependencies:

```bash
cd visionlift-backend
python -m venv venv
# On Windows: venv\Scripts\activate
# On Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python run.py
```

### 2. Launch the Frontend
Navigate to the frontend directory, install dependencies, and start the development server:

```bash
cd frontend
npm install
npm run dev
```

## 🧠 Usage & Gestures
1. Open the frontend application in your browser (typically `http://localhost:5173`).
2. Grant the application permission to access your webcam.
3. Use the following gestures (a live green skeletal overlay will track your hand):
   - ☝️ **ONE**: Go to 1st Floor
   - ✌️ **TWO**: Go to 2nd Floor
   - 🤟 **THREE**: Go to 3rd Floor
   - 👌 **OK**: Go to Ground Floor
   - 🖐️ **OPEN HAND**: Open Door
   - ✊ **CLOSED FIST**: Close Door

## ☁️ Cloud Deployment
VisionLift is now fully safe and optimized for cloud hosting.
- Deploy the `visionlift-backend` to Render, Railway, or Heroku.
- Deploy the `frontend` to Vercel or Netlify.
- Configure the `.env` variables to point the frontend WebSockets to your hosted backend URL.

## 📝 License
This project is open-source and available under the MIT License.
