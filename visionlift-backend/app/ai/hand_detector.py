"""
Hand Detector module for VisionLift Backend.
Uses MediaPipe Hands to detect a single hand and extract 21 landmarks.
"""

import logging
from typing import List, Dict, Tuple, Optional, Any

import cv2
import mediapipe as mp
import numpy as np

# Import Camera for standalone testing if needed
try:
    from app.ai.camera import Camera
except ImportError:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from app.ai.camera import Camera

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class HandDetector:
    """
    A reusable class that wraps MediaPipe Hands to detect a single hand,
    extract its 21 landmarks, and return the handedness (Left/Right).
    """

    def __init__(
        self,
        static_image_mode: bool = False,
        max_num_hands: int = 1,
        model_complexity: int = 1,
        min_detection_confidence: float = 0.7,
        min_tracking_confidence: float = 0.7
    ):
        """
        Initialize the MediaPipe Hands model with specified confidence thresholds.
        """
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles

        self.hands = self.mp_hands.Hands(
            static_image_mode=static_image_mode,
            max_num_hands=max_num_hands,
            model_complexity=model_complexity,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )

        self.current_landmarks: Optional[List[Dict[str, float]]] = None
        self.current_handedness: Optional[str] = None
        
        logger.info("HandDetector initialized with MediaPipe Hands.")

    def detect(self, frame: np.ndarray) -> Tuple[np.ndarray, Optional[List[Dict[str, float]]], Optional[str]]:
        """
        Process the frame to detect a hand and extract landmarks.
        
        Args:
            frame: The BGR image frame from OpenCV.
            
        Returns:
            Tuple[np.ndarray, Optional[List[Dict]], Optional[str]]:
                - Processed frame with drawings (if hand is detected)
                - List of 21 dictionaries containing 'id', 'x', 'y', 'z' landmarks, or None.
                - String 'Left' or 'Right', or None.
        """
        # Convert the BGR image to RGB before processing.
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # To improve performance, mark the image as not writeable to pass by reference.
        rgb_frame.flags.writeable = False
        results = self.hands.process(rgb_frame)
        rgb_frame.flags.writeable = True
        
        self.current_landmarks = None
        self.current_handedness = None

        if results.multi_hand_landmarks and results.multi_handedness:
            # Process only the first detected hand (max_num_hands=1)
            hand_landmarks = results.multi_hand_landmarks[0]
            handedness_info = results.multi_handedness[0]
            
            # Extract handedness
            self.current_handedness = handedness_info.classification[0].label

            # Extract 21 landmarks
            landmarks_list = []
            for idx, lm in enumerate(hand_landmarks.landmark):
                landmarks_list.append({
                    "id": idx,
                    "x": lm.x,
                    "y": lm.y,
                    "z": lm.z
                })
            
            self.current_landmarks = landmarks_list

            # Draw the hand annotations on the frame
            frame = self.draw(frame, hand_landmarks)

        return frame, self.current_landmarks, self.current_handedness

    def draw(self, frame: np.ndarray, hand_landmarks: Any) -> np.ndarray:
        """
        Draw hand landmarks and connections on the frame using MediaPipe utilities.
        """
        self.mp_drawing.draw_landmarks(
            frame,
            hand_landmarks,
            self.mp_hands.HAND_CONNECTIONS,
            self.mp_drawing_styles.get_default_hand_landmarks_style(),
            self.mp_drawing_styles.get_default_hand_connections_style()
        )
        return frame

    def get_landmarks(self) -> Optional[List[Dict[str, float]]]:
        """
        Return the most recently detected landmarks without processing a new frame.
        """
        return self.current_landmarks


if __name__ == "__main__":
    import time
    
    # Test Mode implementation
    print("Starting Hand Detector Test Mode...")
    
    camera = Camera()
    detector = HandDetector()
    
    try:
        camera.start()
    except RuntimeError as e:
        print(f"Error: {e}")
        exit(1)

    window_name = "VisionLift AI - Hand Detection Test"
    prev_time = time.time()
    
    while True:
        success, frame = camera.read()
        if not success or frame is None:
            break

        # Process frame
        processed_frame, landmarks, handedness = detector.detect(frame)

        # Calculate FPS
        current_time = time.time()
        fps_calc = int(1 / (current_time - prev_time)) if current_time > prev_time else 0
        prev_time = current_time

        # Print to terminal if hand detected
        if landmarks:
            print("\n--- Hand Detected ---")
            print(f"Type : {handedness}")
            print("Landmarks :")
            for lm in landmarks:
                print(f"{lm['id']} | X: {lm['x']:.2f} | Y: {lm['y']:.2f} | Z: {lm['z']:.2f}")

        # Overlays
        cv2.putText(processed_frame, f"FPS: {fps_calc}", (20, 40), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2, cv2.LINE_AA)
        
        hands_count = 1 if landmarks else 0
        cv2.putText(processed_frame, f"Detected Hands: {hands_count}", (20, 80), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2, cv2.LINE_AA)
                    
        hand_text = f"Hand: {handedness}" if handedness else "Hand: None"
        cv2.putText(processed_frame, hand_text, (20, 120), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2, cv2.LINE_AA)

        actual_h = int(camera.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        cv2.putText(processed_frame, "VisionLift AI", (20, actual_h - 60), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 200, 0), 2, cv2.LINE_AA)
        cv2.putText(processed_frame, "MediaPipe Hands Active", (20, actual_h - 30), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 200, 0), 2, cv2.LINE_AA)

        cv2.imshow(window_name, processed_frame)

        # Safely exit on 'q' or 'Q'
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == ord('Q'):
            break

    camera.stop()
    cv2.destroyAllWindows()
