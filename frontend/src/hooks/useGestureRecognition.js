import { useState, useEffect } from 'react';
import { gestureClassifier } from '../services/gesture/GestureClassifier';

export const useGestureRecognition = (landmarks, handedness) => {
  const [predictions, setPredictions] = useState([]);

  useEffect(() => {
    if (!landmarks || landmarks.length === 0 || !handedness || handedness.length === 0) {
      setPredictions([]);
      return;
    }

    const results = landmarks.map((lm, i) => gestureClassifier.classify(lm, handedness[i]));
    setPredictions(results);
  }, [landmarks, handedness]);

  return predictions;
};
