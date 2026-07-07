import { useState, useEffect, useRef } from 'react';
import { visionService } from '../services/vision/VisionService';

export const useHandTracking = (videoRef, isPlaying) => {
  const [landmarks, setLandmarks] = useState(null);
  const [handedness, setHandedness] = useState(null);
  const [isAiRunning, setIsAiRunning] = useState(false);
  const [fps, setFps] = useState(0);

  const requestRef = useRef();
  const lastVideoTimeRef = useRef(-1);
  const lastFpsTimeRef = useRef(performance.now());
  const framesRef = useRef(0);

  useEffect(() => {
    let active = true;

    const init = async () => {
      try {
        await visionService.initialize();
        if (active) setIsAiRunning(true);
      } catch (err) {
        console.error("Vision AI init failed:", err);
      }
    };
    init();

    return () => {
      active = false;
      setIsAiRunning(false);
    };
  }, []);

  const track = () => {
    if (videoRef.current && videoRef.current.readyState >= 2 && isAiRunning) {
      const video = videoRef.current;
      const startTimeMs = performance.now();
      
      if (video.currentTime !== lastVideoTimeRef.current) {
        lastVideoTimeRef.current = video.currentTime;
        const results = visionService.detect(video, startTimeMs);
          
        if (results && results.landmarks && results.landmarks.length > 0) {
          setLandmarks(results.landmarks);
          setHandedness(results.handednesses.map(h => h[0].categoryName));
        } else {
          setLandmarks(null);
          setHandedness(null);
        }

        framesRef.current++;
        const now = performance.now();
        if (now - lastFpsTimeRef.current >= 1000) {
          setFps(Math.round((framesRef.current * 1000) / (now - lastFpsTimeRef.current)));
          framesRef.current = 0;
          lastFpsTimeRef.current = now;
        }
      }
    }
    
    if (isPlaying) {
      requestRef.current = requestAnimationFrame(track);
    }
  };

  useEffect(() => {
    if (isPlaying && isAiRunning) {
      requestRef.current = requestAnimationFrame(track);
    } else if (requestRef.current) {
      cancelAnimationFrame(requestRef.current);
    }
    
    return () => {
      if (requestRef.current) {
        cancelAnimationFrame(requestRef.current);
      }
    };
  }, [isPlaying, isAiRunning]);

  return { landmarks, handedness, isAiRunning, fps };
};
