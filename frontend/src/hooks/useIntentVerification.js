import { useState, useEffect, useRef } from 'react';
import { intentVerifier } from '../services/intent/IntentVerifier';

export const useIntentVerification = (prediction, elevatorState) => {
  const [verificationResult, setVerificationResult] = useState(null);
  const prevReason = useRef(null);

  useEffect(() => {
    // Only process if we have a valid prediction attempt (even NONE is an attempt)
    if (!prediction) return;
    
    // We poll this continuously via effect whenever prediction or elevatorState changes
    const result = intentVerifier.verify(prediction, elevatorState);
    if (result) {
      if (result.approved || result.reason !== prevReason.current) {
        setVerificationResult(result);
        prevReason.current = result.reason;
      }
    }
    
  }, [prediction, elevatorState]);

  return verificationResult;
};
