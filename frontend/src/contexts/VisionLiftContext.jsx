import React, { createContext, useState, useEffect, useCallback, useRef } from 'react';
import { wsService } from '../services/websocket';

export const VisionLiftContext = createContext(null);

export const VisionLiftProvider = ({ children }) => {
  const [connectionStatus, setConnectionStatus] = useState('connecting');
  
  // Elevator State
  const [currentFloor, setCurrentFloor] = useState('G');
  const [targetFloor, setTargetFloor] = useState('--');
  const [moving, setMoving] = useState(false);
  const [direction, setDirection] = useState('IDLE');
  const [doorState, setDoorState] = useState('CLOSED');
  const [queue, setQueue] = useState([]);
  
  // AI State
  const [gesture, setGesture] = useState('NONE');
  const [confidence, setConfidence] = useState(0);
  const [fps, setFps] = useState(0);
  const [handDetected, setHandDetected] = useState(false);
  const [aiStatus, setAiStatus] = useState('stopped');
  const [cameraStatus, setCameraStatus] = useState('disconnected');
  const [cameraFrame, setCameraFrame] = useState(null);

  // Activity Log
  const [activityLog, setActivityLog] = useState([]);
  
  const prevDoorState = useRef('CLOSED');
  const prevFloor = useRef('G');
  const prevHand = useRef(false);
  const prevCamera = useRef('disconnected');
  const prevAi = useRef('stopped');
  const prevDirection = useRef('IDLE');
  const prevGesture = useRef('NONE');
  const prevConnection = useRef('connecting');

  const addLog = useCallback((message, category, clear = false) => {
    setActivityLog(prev => {
      const time = new Date().toLocaleTimeString('en-US', { hour12: true, hour: '2-digit', minute: '2-digit', second: '2-digit' });
      const newLog = { id: Date.now() + Math.random(), time, message, category, timestamp: Date.now() };
      
      if (clear) return [newLog];
      
      if (prev.length > 0 && prev[0].message === message && (Date.now() - prev[0].timestamp < 2000)) {
          return prev;
      }
      
      const updated = [newLog, ...prev];
      if (updated.length > 100) updated.pop();
      return updated;
    });
  }, []);

  useEffect(() => {
    wsService.connect();

    const unsubscribe = wsService.subscribe((data) => {
      switch (data.type) {
        case 'connection_status':
          if (data.status === 'connected') {
             if (prevConnection.current === 'disconnected' && connectionStatus === 'disconnected') {
                 addLog('🔄 Backend Reconnected', 'system', true);
             } else {
                 addLog('🌐 Backend Connected', 'system', true);
             }
          } else if (data.status === 'disconnected' && connectionStatus !== 'disconnected') {
             addLog('⚠️ Backend Disconnected', 'error');
          }
          prevConnection.current = data.status;
          setConnectionStatus(data.status);
          break;
          
        case 'system_status':
          setFps(data.fps);
          
          if (data.camera === 'connected' && prevCamera.current !== 'connected') {
            addLog('📷 Camera Connected', 'system');
          } else if ((data.camera === 'disconnected' || data.camera === 'error') && prevCamera.current === 'connected') {
            addLog('📷 Camera Disconnected', 'system');
          }
          prevCamera.current = data.camera;

          if (data.ai === 'running' && prevAi.current !== 'running') {
            addLog('🤖 AI Model Initialized', 'system');
          }
          prevAi.current = data.ai;

          if (data.hand_detected && !prevHand.current) {
            addLog('✋ Hand Detected', 'gesture');
          }
          prevHand.current = data.hand_detected;

          if (data.gesture !== 'NONE' && data.gesture !== 'UNKNOWN' && prevGesture.current !== data.gesture) {
            addLog('⏳ Gesture Stability Started', 'gesture');
          }
          prevGesture.current = data.gesture;

          setHandDetected(data.hand_detected);
          setGesture(data.gesture);
          setCameraStatus(data.camera);
          setAiStatus(data.ai);
          break;

        case 'camera_frame':
          setCameraFrame(data.frame);
          break;

        case 'elevator_state':
          const floorStr = data.current_floor === 0 ? 'G' : data.current_floor.toString();
          setCurrentFloor(floorStr);
          setTargetFloor(data.target_floor !== null ? (data.target_floor === 0 ? 'G' : data.target_floor.toString()) : '--');
          setMoving(data.moving);
          setQueue(data.queue);
          
          if (data.direction === 'UP' && prevDirection.current !== 'UP') addLog('⬆️ Elevator Moving Up', 'elevator');
          else if (data.direction === 'DOWN' && prevDirection.current !== 'DOWN') addLog('⬇️ Elevator Moving Down', 'elevator');
          else if (data.direction === 'IDLE' && prevDirection.current !== 'IDLE' && (prevDirection.current === 'UP' || prevDirection.current === 'DOWN')) {
            addLog('🏁 Arrived at Destination', 'elevator');
          }
          prevDirection.current = data.direction;
          setDirection(data.direction);
          
          if (data.door !== prevDoorState.current) {
             if (data.door === 'OPENING') addLog('🚪 Door Opening', 'elevator');
             if (data.door === 'CLOSING') addLog('🚪 Door Closing', 'elevator');
             prevDoorState.current = data.door;
          }
          setDoorState(data.door);
          break;
          
        case 'queue_update':
          setQueue(data.queue);
          break;
          
        case 'gesture_command':
          setConfidence(data.confidence);
          addLog('✅ Gesture Verified', 'success');
          
          if (data.command === 'FLOOR_1') addLog('☝️ Floor 1 Gesture Recognized', 'gesture');
          else if (data.command === 'FLOOR_2') addLog('✌️ Floor 2 Gesture Recognized', 'gesture');
          else if (data.command === 'FLOOR_3') addLog('🤟 Floor 3 Gesture Recognized', 'gesture');
          else if (data.command === 'OPEN_DOOR') addLog('✋ Door Open Gesture Recognized', 'gesture');
          else if (data.command === 'CLOSE_DOOR') addLog('✊ Door Close Gesture Recognized', 'gesture');
          break;
          
        case 'floor_update':
          const newFloorStr = data.current_floor === 0 ? 'G' : data.current_floor.toString();
          setCurrentFloor(newFloorStr);
          if (newFloorStr !== prevFloor.current) {
            addLog(`🏢 Passing Floor ${newFloorStr}`, 'elevator');
            prevFloor.current = newFloorStr;
          }
          break;

        case 'system_error':
          if (data.message === "Camera Disconnected") {
            addLog('⚠️ Camera Lost', 'error');
          } else {
            addLog(`⚠️ ${data.message}`, 'error');
          }
          break;

        default:
          break;
      }
    });

    return () => {
      unsubscribe();
      wsService.disconnect();
    };
  }, [addLog]);

  return (
    <VisionLiftContext.Provider value={{
      connectionStatus, currentFloor, targetFloor, moving, direction,
      doorState, queue, gesture, confidence, fps, handDetected,
      aiStatus, cameraStatus, activityLog, cameraFrame
    }}>
      {children}
    </VisionLiftContext.Provider>
  );
};
