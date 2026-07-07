import React, { createContext, useState, useEffect, useCallback, useRef } from 'react';
import { wsService } from '../services/websocket';
import { useCamera } from '../hooks/useCamera';
import { useHandTracking } from '../hooks/useHandTracking';
import { useGestureRecognition } from '../hooks/useGestureRecognition';
import { useIntentVerification } from '../hooks/useIntentVerification';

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
  
  // Activity Log
  const [activityLog, setActivityLog] = useState([]);
  
  const videoRef = useRef(null);

  // New Local AI Pipeline
  const { cameraStatus, startCamera, stopCamera } = useCamera(videoRef);
  const { landmarks, handedness, isAiRunning, fps } = useHandTracking(videoRef, cameraStatus === 'connected');
  const predictions = useGestureRecognition(landmarks, handedness);
  
  const elevatorState = { currentFloor, moving, door: doorState };
  const verificationResults = useIntentVerification(predictions, elevatorState);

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

  // Handle Intent Verification Success
  useEffect(() => {
    if (verificationResults && verificationResults.length > 0) {
      verificationResults.forEach(result => {
        if (result.approved) {
          const pred = predictions[result.handIndex] || {};
          // Broadcast to Backend
          wsService.send({
            type: "gesture_command",
            command: result.command,
            gesture: pred.gesture || "UNKNOWN",
            confidence: pred.confidence || 0,
            timestamp: result.timestamp
          });
          
          // Local Logging
          addLog(`✅ Gesture Verified (Hand ${result.handIndex + 1})`, 'success');
          const cmd = result.command;
          if (cmd === 'FLOOR_1') addLog('☝️ Floor 1 Gesture Recognized', 'gesture');
          else if (cmd === 'FLOOR_2') addLog('✌️ Floor 2 Gesture Recognized', 'gesture');
          else if (cmd === 'FLOOR_3') addLog('🤟 Floor 3 Gesture Recognized', 'gesture');
          else if (cmd === 'OPEN_DOOR') addLog('✋ Door Open Gesture Recognized', 'gesture');
          else if (cmd === 'CLOSE_DOOR') addLog('✊ Door Close Gesture Recognized', 'gesture');
        }
      });
    }
  }, [verificationResults, predictions, addLog]);

  // Local State Logging
  useEffect(() => {
    if (cameraStatus === 'connected' && prevCamera.current !== 'connected') {
      addLog('📷 Browser Camera Connected', 'system');
    } else if ((cameraStatus === 'disconnected' || cameraStatus === 'error') && prevCamera.current === 'connected') {
      addLog('📷 Browser Camera Disconnected', 'system');
    }
    prevCamera.current = cameraStatus;

    if (isAiRunning && prevAi.current !== true) {
      addLog('🤖 Local MediaPipe Initialized', 'system');
    }
    prevAi.current = isAiRunning;

    const handDetected = landmarks && landmarks.length > 0;
    if (handDetected && !prevHand.current) {
      addLog('✋ Hand Tracked Locally', 'gesture');
    }
    prevHand.current = handDetected;

    const mainGesture = (predictions && predictions.length > 0) ? predictions[0].gesture : 'NONE';
    if (mainGesture !== 'NONE' && mainGesture !== 'UNKNOWN' && prevGesture.current !== mainGesture) {
      addLog('⏳ Local Intent Verification Started', 'gesture');
    }
    prevGesture.current = mainGesture;

  }, [cameraStatus, isAiRunning, landmarks, predictions, addLog]);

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

        // Note: system_status, camera_frame, gesture_command from backend are removed or ignored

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
            // Backend camera error ignored, we use local camera now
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
      doorState, queue, activityLog,
      
      // AI States mapped from new local hooks
      videoRef,
      cameraStatus,
      aiStatus: isAiRunning ? 'running' : 'stopped',
      handDetected: landmarks && landmarks.length > 0,
      gesture: (predictions && predictions.length > 0) ? (predictions.map(p => p.gesture).filter(g => g !== 'NONE').join(' | ') || 'NONE') : 'NONE',
      confidence: (predictions && predictions.length > 0) ? Math.max(...predictions.map(p => p.confidence)) : 0,
      fps: fps,
      landmarks,
      handedness
    }}>
      {children}
    </VisionLiftContext.Provider>
  );
};
