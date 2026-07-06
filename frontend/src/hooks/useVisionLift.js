import { useContext } from 'react';
import { VisionLiftContext } from '../contexts/VisionLiftContext';

export const useVisionLift = () => {
  const context = useContext(VisionLiftContext);
  if (!context) {
    throw new Error('useVisionLift must be used within a VisionLiftProvider');
  }
  return context;
};
