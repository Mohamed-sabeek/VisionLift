"""
Gesture Classifier module for VisionLift Backend.
Analyzes 21 MediaPipe hand landmarks to classify specific elevator gestures.
"""

import json
import logging
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass, asdict

import cv2

# Import HandDetector and Camera for standalone testing
try:
    from app.ai.hand_detector import HandDetector
    from app.ai.camera import Camera
    from app.config import OK_GESTURE_DISTANCE, FINGER_EXTENSION_THRESHOLD, DEBUG_GESTURES
except ImportError:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from app.ai.hand_detector import HandDetector
    from app.ai.camera import Camera
    try:
        from app.config import OK_GESTURE_DISTANCE, FINGER_EXTENSION_THRESHOLD, DEBUG_GESTURES
    except ImportError:
        OK_GESTURE_DISTANCE = 0.05
        FINGER_EXTENSION_THRESHOLD = 0.04
        DEBUG_GESTURES = True

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


@dataclass
class GesturePrediction:
    """Structured format for gesture predictions."""
    gesture: str
    action: Optional[str]
    confidence: float
    valid: bool

    def to_dict(self) -> dict:
        return asdict(self)


class GestureClassifier:
    """
    A robust rule-based gesture classifier analyzing MediaPipe hand landmarks.
    Designed to be easily swappable with an ML model in the future.
    """

    def __init__(self):
        logger.info("GestureClassifier initialized.")
        # Predefine mapping between gestures and system actions
        self.action_map = {
            "OK": "FLOOR_G",
            "ONE": "FLOOR_1",
            "TWO": "FLOOR_2",
            "THREE": "FLOOR_3",
            "OPEN_HAND": "OPEN_DOOR",
            "CLOSED_FIST": "CLOSE_DOOR"
        }

    def detect_finger_states(self, landmarks: List[Dict[str, float]], handedness: str) -> Dict[str, bool]:
        """
        Determines the extended/closed state of each finger.
        """
        states = {
            "thumb": self._detect_thumb(landmarks, handedness),
            "index": self._detect_finger(landmarks, 5, 8),
            "middle": self._detect_finger(landmarks, 9, 12),
            "ring": self._detect_finger(landmarks, 13, 16),
            "pinky": self._detect_finger(landmarks, 17, 20)
        }
        return states

    def _detect_thumb(self, landmarks: List[Dict[str, float]], handedness: str) -> bool:
        """
        Thumb detection relies on the x-coordinate and handedness.
        MediaPipe x=0 is left, x=1 is right.
        """
        # Usually, if right hand is facing camera, thumb tip (4) is to the left (smaller x) of IP (3).
        if handedness == "Right":
            return landmarks[4]["x"] < landmarks[3]["x"]
        else:
            return landmarks[4]["x"] > landmarks[3]["x"]

    def _detect_finger(self, landmarks: List[Dict[str, float]], mcp_idx: int, tip_idx: int) -> bool:
        """
        Generic finger detection using y-coordinate (assuming upright hand).
        If the tip (smaller y) is above the PIP joint, it is extended.
        """
        pip_idx = mcp_idx + 1
        return landmarks[tip_idx]["y"] < landmarks[pip_idx]["y"]

    def _calculate_confidence(self, states: Dict[str, bool], expected_states: Dict[str, bool]) -> float:
        """
        Rule-based confidence generation. Matches the boolean states against expected.
        """
        match_count = sum(1 for finger, state in states.items() if state == expected_states.get(finger))
        
        if match_count == 5:
            return 0.98  # Perfect match
        elif match_count == 4:
            return 0.83  # Minor ambiguity
        elif match_count == 3:
            return 0.62  # Weak match
        else:
            return 0.35  # Unknown/Below threshold

    def distanceBetweenLandmarks(self, lm1: Dict[str, float], lm2: Dict[str, float]) -> float:
        """Returns the normalized Euclidean distance between two landmarks."""
        import math
        return math.sqrt((lm1["x"] - lm2["x"])**2 + (lm1["y"] - lm2["y"])**2 + (lm1.get("z", 0) - lm2.get("z", 0))**2)

    def isFingerExtended(self, landmarks: List[Dict[str, float]], tip_idx: int, pip_idx: int) -> bool:
        """Determines if a finger is extended by checking if tip is higher than PIP."""
        return landmarks[tip_idx]["y"] < (landmarks[pip_idx]["y"] - FINGER_EXTENSION_THRESHOLD)

    def isFingerFolded(self, landmarks: List[Dict[str, float]], tip_idx: int, pip_idx: int) -> bool:
        """Determines if a finger is folded."""
        return not self.isFingerExtended(landmarks, tip_idx, pip_idx)

    def isOkGesture(self, landmarks: List[Dict[str, float]]) -> Tuple[bool, float, bool, bool, bool]:
        """
        Check if the gesture is the OK sign.
        1. Thumb Tip (4) close to Index Tip (8)
        2. Middle (12) extended
        3. Ring (16) extended
        4. Little (20) extended
        """
        dist = self.distanceBetweenLandmarks(landmarks[4], landmarks[8])
        
        # Check fingers
        m_ext = self.isFingerExtended(landmarks, 12, 10)
        r_ext = self.isFingerExtended(landmarks, 16, 14)
        p_ext = self.isFingerExtended(landmarks, 20, 18)
        
        ok_detected = (dist < OK_GESTURE_DISTANCE) and m_ext and r_ext and p_ext
        
        if DEBUG_GESTURES:
            logger.info(f"Thumb-Index Distance : {dist:.3f}")
            logger.info(f"Middle : {'Extended' if m_ext else 'Folded'}")
            logger.info(f"Ring : {'Extended' if r_ext else 'Folded'}")
            logger.info(f"Little : {'Extended' if p_ext else 'Folded'}")
            logger.info(f"Gesture : {'GROUND_FLOOR' if ok_detected else 'UNKNOWN'}")
            
        return ok_detected, dist, m_ext, r_ext, p_ext

    def classify(self, landmarks: Optional[List[Dict[str, float]]], handedness: Optional[str]) -> GesturePrediction:
        """
        Classifies the gesture based on landmark data.
        """
        if not landmarks or not handedness:
            return GesturePrediction(gesture="NONE", action=None, confidence=0.0, valid=False)
            
        states = self.detect_finger_states(landmarks, handedness)
        
        t, i, m, r, p = states["thumb"], states["index"], states["middle"], states["ring"], states["pinky"]
        
        # Expected gesture definitions
        gestures = {
            # ☝️ ONE: index up, others down
            "ONE": {"thumb": False, "index": True, "middle": False, "ring": False, "pinky": False},
            
            # ✌️ TWO: index and middle up, others down
            "TWO": {"thumb": False, "index": True, "middle": True, "ring": False, "pinky": False},
            
            # 🤟 THREE (ASL/Emoji): thumb, index, pinky up
            "THREE": {"thumb": True, "index": True, "middle": False, "ring": False, "pinky": True},
            
            # ✋ OPEN_HAND: all up
            "OPEN_HAND": {"thumb": True, "index": True, "middle": True, "ring": True, "pinky": True},
            
            # ✊ CLOSED_FIST: all down
            "CLOSED_FIST": {"thumb": False, "index": False, "middle": False, "ring": False, "pinky": False}
        }

        # Check conditions
        
        is_ok, dist, m_ext, r_ext, p_ext = self.isOkGesture(landmarks)
        if is_ok:
            conf = max(0.85, 1.0 - (dist / OK_GESTURE_DISTANCE))
            return GesturePrediction(gesture="GROUND_FLOOR", action=self.action_map["OK"], confidence=conf, valid=True)

        if not t and i and not m and not r and not p:
            conf = self._calculate_confidence(states, gestures["ONE"])
            return GesturePrediction(gesture="ONE", action=self.action_map["ONE"], confidence=conf, valid=True)
            
        elif not t and i and m and not r and not p:
            conf = self._calculate_confidence(states, gestures["TWO"])
            return GesturePrediction(gesture="TWO", action=self.action_map["TWO"], confidence=conf, valid=True)
            
        elif t and i and not m and not r and p:
            conf = self._calculate_confidence(states, gestures["THREE"])
            return GesturePrediction(gesture="THREE", action=self.action_map["THREE"], confidence=conf, valid=True)
            
        elif t and i and m and r and p:
            conf = self._calculate_confidence(states, gestures["OPEN_HAND"])
            return GesturePrediction(gesture="OPEN_HAND", action=self.action_map["OPEN_HAND"], confidence=conf, valid=True)
            
        elif not t and not i and not m and not r and not p:
            conf = self._calculate_confidence(states, gestures["CLOSED_FIST"])
            return GesturePrediction(gesture="CLOSED_FIST", action=self.action_map["CLOSED_FIST"], confidence=conf, valid=True)
            
        # UNKNOWN gesture
        return GesturePrediction(gesture="UNKNOWN", action=None, confidence=0.18, valid=False)


if __name__ == "__main__":
    import time
    
    print("Starting Gesture Classifier Test Mode...")
    
    camera = Camera()
    detector = HandDetector()
    classifier = GestureClassifier()
    
    try:
        camera.start()
    except RuntimeError as e:
        print(f"Error: {e}")
        exit(1)

    window_name = "VisionLift AI - Gesture Recognition"
    prev_time = time.time()
    
    while True:
        success, frame = camera.read()
        if not success or frame is None:
            break

        # Process frame to get landmarks
        processed_frame, hands = detector.detect(frame)
        
        # Calculate FPS
        current_time = time.time()
        fps_calc = int(1 / (current_time - prev_time)) if current_time > prev_time else 0
        prev_time = current_time

        # Top Left Overlays
        cv2.putText(processed_frame, f"FPS: {fps_calc}", (20, 40), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2, cv2.LINE_AA)
        
        y_offset = 80
        for i, hand in enumerate(hands):
            # Classify gesture
            prediction = classifier.classify(hand["landmarks"], hand["handedness"])
            
            # Print structured result if hand is present
            if prediction.gesture != "NONE":
                print(f"\n--- Hand {i+1} ---")
                print(json.dumps(prediction.to_dict(), indent=2))
                
            cv2.putText(processed_frame, f"Hand {i+1}: {hand['handedness']}", (20, y_offset), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2, cv2.LINE_AA)
            y_offset += 30
            
            cv2.putText(processed_frame, f"Gesture: {prediction.gesture}", (20, y_offset), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2, cv2.LINE_AA)
            y_offset += 30
            
            action_text = prediction.action if prediction.action else "None"
            cv2.putText(processed_frame, f"Action: {action_text}", (20, y_offset), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2, cv2.LINE_AA)
            y_offset += 30
            
            conf_text = f"Confidence: {int(prediction.confidence * 100)}%"
            cv2.putText(processed_frame, conf_text, (20, y_offset), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2, cv2.LINE_AA)
            y_offset += 50

        # Bottom Left
        actual_h = int(camera.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        cv2.putText(processed_frame, "VisionLift AI", (20, actual_h - 60), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 200, 0), 2, cv2.LINE_AA)
        cv2.putText(processed_frame, "Gesture Recognition Active", (20, actual_h - 30), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 200, 0), 2, cv2.LINE_AA)

        cv2.imshow(window_name, processed_frame)

        # Safely exit on 'q' or 'Q'
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == ord('Q'):
            break

    camera.stop()
    cv2.destroyAllWindows()
