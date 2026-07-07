import { useState, useEffect, useRef } from 'react';
import { IntentVerifier } from '../services/intent/IntentVerifier';

export const useIntentVerification = (predictions, elevatorState) => {
  const [verificationResults, setVerificationResults] = useState([]);
  const verifiersRef = useRef([new IntentVerifier(), new IntentVerifier()]);
  const prevReasons = useRef([null, null]);

  useEffect(() => {
    if (!predictions || predictions.length === 0) {
      verifiersRef.current.forEach(v => v.resetGestureTimer());
      setVerificationResults([]);
      return;
    }
    
    let newResults = [];
    predictions.forEach((pred, i) => {
      if (i < 2) {
        const result = verifiersRef.current[i].verify(pred, elevatorState);
        if (result) {
          if (result.approved || result.reason !== prevReasons.current[i]) {
            prevReasons.current[i] = result.reason;
            newResults.push({ ...result, handIndex: i });
          }
        }
      }
    });

    if (newResults.length > 0) {
      setVerificationResults(newResults);
    }
    
  }, [predictions, elevatorState]);

  return verificationResults;
};
