import { useState, useEffect, useCallback } from 'react';
import { cameraService } from '../services/camera/CameraService';

export const useCamera = (videoRef) => {
  const [cameraStatus, setCameraStatus] = useState('disconnected');
  const [error, setError] = useState(null);

  const startCamera = useCallback(async () => {
    try {
      setCameraStatus('connecting');
      await cameraService.start(videoRef);
    } catch (err) {
      setError(err);
      setCameraStatus('error');
    }
  }, [videoRef]);

  const stopCamera = useCallback(() => {
    cameraService.stop();
  }, []);

  useEffect(() => {
    const unsubscribe = cameraService.subscribe((data) => {
      setCameraStatus(data.status);
      if (data.error) setError(data.error);
    });
    
    // Auto start if videoRef is ready
    if (videoRef && videoRef.current && cameraStatus === 'disconnected') {
      startCamera();
    }

    return () => {
      unsubscribe();
    };
  }, [videoRef, startCamera, cameraStatus]);

  return { cameraStatus, error, startCamera, stopCamera };
};
