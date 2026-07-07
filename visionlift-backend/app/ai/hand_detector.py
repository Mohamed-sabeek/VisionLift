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
        max_num_hands: int = 2,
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

        self.current_hands: List[Dict[str, Any]] = []
        
        logger.info("HandDetector initialized with MediaPipe Hands.")

    def detect(self, frame: np.ndarray) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
        """
        Process the frame to detect hands and extract landmarks.
        
        Args:
            frame: The BGR image frame from OpenCV.
            
        Returns:
            Tuple[np.ndarray, List[Dict[str, Any]]]:
                - Processed frame with drawings
                - List of hand dictionaries, each containing:
                    - 'landmarks': List of 21 landmark dicts
                    - 'handedness': String ('Left' or 'Right')
        """
        # Convert the BGR image to RGB before processing.
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # To improve performance, mark the image as not writeable to pass by reference.
        rgb_frame.flags.writeable = False
        results = self.hands.process(rgb_frame)
        rgb_frame.flags.writeable = True
        
        self.current_hands = []

        if results.multi_hand_landmarks and results.multi_handedness:
            # Process all detected hands up to max_num_hands
            for hand_landmarks, handedness_info in zip(results.multi_hand_landmarks, results.multi_handedness):
                
                # Extract handedness
                handedness = handedness_info.classification[0].label

                # Extract 21 landmarks
                landmarks_list = []
                for idx, lm in enumerate(hand_landmarks.landmark):
                    landmarks_list.append({
                        "id": idx,
                        "x": lm.x,
                        "y": lm.y,
                        "z": lm.z
                    })
                
                self.current_hands.append({
                    "landmarks": landmarks_list,
                    "handedness": handedness
                })

                # Draw the hand annotations on the frame
                frame = self.draw(frame, hand_landmarks)

        return frame, self.current_hands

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

    def get_hands(self) -> List[Dict[str, Any]]:
        """
        Return the most recently detected hands without processing a new frame.
        """
        return self.current_hands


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
        processed_frame, hands = detector.detect(frame)

        # Calculate FPS
        current_time = time.time()
        fps_calc = int(1 / (current_time - prev_time)) if current_time > prev_time else 0
        prev_time = current_time

        # Print to terminal if hand detected
        if hands:
            print(f"\n--- {len(hands)} Hand(s) Detected ---")
            for i, hand in enumerate(hands):
                print(f"Hand {i+1} Type : {hand['handedness']}")
                # print("Landmarks :")
                # for lm in hand['landmarks']:
                #     print(f"{lm['id']} | X: {lm['x']:.2f} | Y: {lm['y']:.2f} | Z: {lm['z']:.2f}")

        # Overlays
        cv2.putText(processed_frame, f"FPS: {fps_calc}", (20, 40), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2, cv2.LINE_AA)
        
        cv2.putText(processed_frame, f"Detected Hands: {len(hands)}", (20, 80), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2, cv2.LINE_AA)
                    
        for i, hand in enumerate(hands):
            cv2.putText(processed_frame, f"Hand {i+1}: {hand['handedness']}", (20, 120 + (i*40)), 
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
