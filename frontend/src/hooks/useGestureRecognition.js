import { useState, useEffect } from 'react';
import { gestureClassifier } from '../services/gesture/GestureClassifier';

export const useGestureRecognition = (landmarks, handedness) => {
  const [prediction, setPrediction] = useState({
    gesture: "NONE",
    action: null,
    confidence: 0,
    valid: false
  });

  useEffect(() => {
    if (!landmarks || !handedness) {
      setPrediction({ gesture: "NONE", action: null, confidence: 0, valid: false });
      return;
    }

    const result = gestureClassifier.classify(landmarks, handedness);
    setPrediction(result);
  }, [landmarks, handedness]);

  return prediction;
};
