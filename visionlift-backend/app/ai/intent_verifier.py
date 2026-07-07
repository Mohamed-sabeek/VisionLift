"""
Intent Verification module for VisionLift Backend.
Filters out accidental gestures through stability, cooldown, and state validation checks.
Now supports multiple simultaneous hands through MultiHandVerifier.
"""

import time
import logging
from typing import Optional, Dict, Tuple, List, Any
from enum import Enum
from dataclasses import dataclass, asdict
from datetime import datetime
import math

import cv2

# Import earlier modules for standalone testing
try:
    from app.ai.gesture_classifier import GesturePrediction, GestureClassifier
    from app.ai.hand_detector import HandDetector
    from app.ai.camera import Camera
    from app.config import GESTURE_STABILITY_TIME, COMMAND_COOLDOWN
except ImportError:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from app.ai.gesture_classifier import GesturePrediction, GestureClassifier
    from app.ai.hand_detector import HandDetector
    from app.ai.camera import Camera
    try:
        from app.config import GESTURE_STABILITY_TIME, COMMAND_COOLDOWN
    except ImportError:
        GESTURE_STABILITY_TIME = 0.8
        COMMAND_COOLDOWN = 1.5

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class VerificationState(Enum):
    """Simple command state machine."""
    WAITING = "WAITING"
    DETECTING = "DETECTING"
    VERIFYING = "VERIFYING"
    CONFIRMED = "CONFIRMED"


@dataclass
class VerifiedCommand:
    """Structured output for verified commands."""
    approved: bool
    command: Optional[str]
    reason: str
    timestamp: str

    def to_dict(self) -> dict:
        return asdict(self)


class IntentVerifier:
    """
    Engine to determine if a gesture should become an actionable elevator command.
    Maintains session state for a single tracked hand.
    """

    def __init__(self):
        """Initializes IntentVerifier with time-based stability and cooldown."""
        self.stability_time = GESTURE_STABILITY_TIME
        self.cooldown_time = COMMAND_COOLDOWN
        
        # Internal simulated elevator state
        self.elevator_state = {
            "current_floor": "G",
            "moving": False,
            "door": "closed"
        }
        
        # State Variables
        self.current_state = VerificationState.WAITING
        self.current_gesture: Optional[str] = None
        self.tracking_action: Optional[str] = None
        self.gesture_start_time: float = 0.0
        
        self.last_verified_gesture: Optional[str] = None
        self.last_command_time: float = 0.0
        
        logger.debug("IntentVerifier initialized for a single hand.")

    def start_gesture_timer(self, gesture: str, action: Optional[str]) -> None:
        """Starts the timer for a new gesture."""
        self.current_gesture = gesture
        self.tracking_action = action
        self.gesture_start_time = time.monotonic()
        self.current_state = VerificationState.DETECTING
        logger.info(f"Gesture Started: {gesture}")

    def reset_gesture_timer(self) -> None:
        """Resets the tracking state and duplicate filter."""
        if self.current_state != VerificationState.WAITING:
            logger.info("Gesture Reset")
        self.current_state = VerificationState.WAITING
        self.current_gesture = None
        self.tracking_action = None
        self.gesture_start_time = 0.0
        self.last_verified_gesture = None

    def is_gesture_stable(self, gesture: str) -> bool:
        """Checks if the gesture has been held for the required time."""
        if not self.current_gesture or gesture != self.current_gesture:
            return False
            
        elapsed_time = time.monotonic() - self.gesture_start_time
        if elapsed_time >= self.stability_time:
            if self.current_state != VerificationState.VERIFYING and self.current_state != VerificationState.CONFIRMED:
                self.current_state = VerificationState.VERIFYING
                logger.info(f"Gesture Stable. Elapsed Time: {elapsed_time:.2f} sec")
            return True
            
        return False

    def is_cooldown_active(self) -> bool:
        """Checks if the system is currently in cooldown mode."""
        return (time.monotonic() - self.last_command_time) < self.cooldown_time

    def check_elevator_state(self, action: str) -> Tuple[bool, str]:
        """
        Validates the command against the physical state of the elevator.
        """
        floor_map = {"FLOOR_1": "1", "FLOOR_2": "2", "FLOOR_3": "3", "FLOOR_G": "G"}
        
        if self.elevator_state["moving"]:
            return False, "Elevator is Moving"
            
        if action in floor_map:
            target_floor = floor_map[action]
            if target_floor == str(self.elevator_state["current_floor"]):
                return False, "Floor Already Selected"
                
        if action == "OPEN_DOOR":
            if self.elevator_state["door"] == "open":
                return False, "Door Already Open"
                
        if action == "CLOSE_DOOR":
            if self.elevator_state["door"] == "closed":
                return False, "Door Already Closed"
                
        return True, "Valid State"

    def approve_command(self, action: str) -> VerifiedCommand:
        """
        Marks a command as approved and updates internal trackers.
        """
        self.last_verified_gesture = action
        self.last_command_time = time.monotonic()
        self.current_state = VerificationState.CONFIRMED
        
        # Simulate state change for testing purposes
        if action in ["FLOOR_1", "FLOOR_2", "FLOOR_3", "FLOOR_G"]:
            pass
        elif action == "OPEN_DOOR":
            self.elevator_state["door"] = "open"
        elif action == "CLOSE_DOOR":
            self.elevator_state["door"] = "closed"
            
        logger.info(f"Command Approved: {action}")
        logger.info("Cooldown Started")
        
        return VerifiedCommand(
            approved=True,
            command=action,
            reason="Command Approved",
            timestamp=datetime.now().isoformat()
        )

    def verify(self, prediction: GesturePrediction) -> VerifiedCommand:
        """
        Main pipeline to verify a predicted gesture.
        """
        if not prediction.valid or prediction.gesture == "NONE" or prediction.gesture == "UNKNOWN":
            self.reset_gesture_timer()
            return VerifiedCommand(False, None, "Gesture Not Present", datetime.now().isoformat())

        if prediction.gesture != self.current_gesture:
            self.start_gesture_timer(prediction.gesture, prediction.action)
            return VerifiedCommand(False, None, "Detecting Gesture", datetime.now().isoformat())
            
        if not self.is_gesture_stable(prediction.gesture):
            return VerifiedCommand(False, None, "Gesture Not Stable", datetime.now().isoformat())
            
        action = self.tracking_action
        if not action:
            self.reset_gesture_timer()
            return VerifiedCommand(False, None, "Invalid Action", datetime.now().isoformat())
            
        cooldown_active = self.is_cooldown_active()
        is_dup = (action == self.last_verified_gesture)
        is_valid_state, state_reason = self.check_elevator_state(action)
        
        approved = not cooldown_active and not is_dup and is_valid_state
        
        if not approved:
            reason = "Cooldown Active" if cooldown_active else ("Duplicate Command Ignored" if is_dup else state_reason)
            return VerifiedCommand(False, None, reason, datetime.now().isoformat())
            
        return self.approve_command(action)


class MultiHandVerifier:
    """
    Manages multiple IntentVerifier sessions, tracking hands across frames using wrist distance.
    """
    
    def __init__(self):
        self.sessions: Dict[int, IntentVerifier] = {}
        self.last_seen_wrist: Dict[int, Tuple[float, float]] = {}
        self.last_seen_time: Dict[int, float] = {}
        self.next_id = 1
        
        self.tracking_timeout = 0.5  # seconds before dropping a hand
        self.max_distance = 0.3      # normalized coordinate distance to match wrist
        
        logger.info("MultiHandVerifier initialized to track up to max_num_hands.")

    def sync_elevator_state(self, current_floor: str, moving: bool, door: str) -> None:
        """Sync global elevator state to all active hand sessions."""
        for verifier in self.sessions.values():
            verifier.elevator_state["current_floor"] = current_floor
            verifier.elevator_state["moving"] = moving
            verifier.elevator_state["door"] = door

    def get_elevator_state(self) -> Dict[str, Any]:
        """Gets current internal elevator state for a new session or testing."""
        if self.sessions:
            return list(self.sessions.values())[0].elevator_state.copy()
        return {"current_floor": "G", "moving": False, "door": "closed"}

    def verify_hands(self, hands: List[Dict[str, Any]], predictions: List[GesturePrediction]) -> Dict[int, VerifiedCommand]:
        """
        Takes a list of detected hands and their predictions in the current frame,
        associates them with existing sessions (or creates new ones), and runs verify on each.
        
        Returns:
            Dict mapping Hand Session ID to its VerifiedCommand.
        """
        current_time = time.monotonic()
        results: Dict[int, VerifiedCommand] = {}
        
        # 1. Cleanup lost hands
        to_remove = [k for k, v in self.last_seen_time.items() if current_time - v > self.tracking_timeout]
        for k in to_remove:
            del self.sessions[k]
            del self.last_seen_wrist[k]
            del self.last_seen_time[k]
            logger.info(f"Hand tracking lost. Session {k} dropped.")

        if not hands:
            return results

        # 2. Greedy match hands to existing sessions based on wrist proximity
        matched_sessions = {} # current hand index -> session id
        
        for i, (hand, pred) in enumerate(zip(hands, predictions)):
            # Wrist is landmark 0
            wrist = hand["landmarks"][0]
            hx, hy = wrist["x"], wrist["y"]
            
            best_id = None
            best_dist = float('inf')
            
            for session_id, (wx, wy) in self.last_seen_wrist.items():
                if session_id in matched_sessions.values():
                    continue # already matched to another hand in this frame
                
                dist = math.sqrt((hx - wx)**2 + (hy - wy)**2)
                if dist < self.max_distance and dist < best_dist:
                    best_dist = dist
                    best_id = session_id
                    
            if best_id is not None:
                matched_sessions[i] = best_id

        # 3. Verify each hand using matched session or create a new session
        for i, (hand, pred) in enumerate(zip(hands, predictions)):
            wrist = hand["landmarks"][0]
            hx, hy = wrist["x"], wrist["y"]
            
            if i in matched_sessions:
                session_id = matched_sessions[i]
            else:
                session_id = self.next_id
                self.next_id += 1
                self.sessions[session_id] = IntentVerifier()
                self.sessions[session_id].elevator_state = self.get_elevator_state()
                logger.info(f"New hand detected. Started Session {session_id}.")
                
            self.last_seen_wrist[session_id] = (hx, hy)
            self.last_seen_time[session_id] = current_time
            
            results[session_id] = self.sessions[session_id].verify(pred)
            
        return results


if __name__ == "__main__":
    print("Starting Multi-Hand Intent Verifier Test Mode...")
    
    camera = Camera()
    detector = HandDetector()
    classifier = GestureClassifier()
    multi_verifier = MultiHandVerifier()
    
    try:
        camera.start()
    except RuntimeError as e:
        print(f"Error: {e}")
        exit(1)

    window_name = "VisionLift AI - Intent Verification"
    
    while True:
        success, frame = camera.read()
        if not success or frame is None:
            break

        # AI Pipeline
        processed_frame, hands = detector.detect(frame)
        
        predictions = []
        for hand in hands:
            pred = classifier.classify(hand["landmarks"], hand["handedness"])
            predictions.append(pred)
            
        results = multi_verifier.verify_hands(hands, predictions)

        # Visual Overlays
        actual_h = int(camera.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        y_offset = 40
        for session_id, result in results.items():
            verifier = multi_verifier.sessions[session_id]
            pred = predictions[list(results.keys()).index(session_id)]
            
            cv2.putText(processed_frame, f"Hand {session_id} - Gesture: {pred.gesture}", (20, y_offset), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2, cv2.LINE_AA)
            y_offset += 30
            
            conf = int(pred.confidence * 100)
            cv2.putText(processed_frame, f"Conf: {conf}% | State: {verifier.current_state.value}", (20, y_offset), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2, cv2.LINE_AA)
            y_offset += 30
                        
            if verifier.current_state in [VerificationState.DETECTING, VerificationState.VERIFYING]:
                elapsed = time.monotonic() - verifier.gesture_start_time
                cv2.putText(processed_frame, f"Stable: {elapsed:.2f} / {verifier.stability_time:.2f} sec", (20, y_offset), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2, cv2.LINE_AA)
            elif verifier.current_state == VerificationState.CONFIRMED:
                cv2.putText(processed_frame, f"Verified: {result.command}", (20, y_offset), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2, cv2.LINE_AA)
            else:
                cv2.putText(processed_frame, f"Waiting...", (20, y_offset), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2, cv2.LINE_AA)
            y_offset += 30
            
            cooldown_rem = max(0.0, verifier.cooldown_time - (time.monotonic() - verifier.last_command_time))
            cooldown_color = (0, 0, 255) if cooldown_rem > 0 else (0, 255, 0)
            cv2.putText(processed_frame, f"Cooldown: {cooldown_rem:.1f}s", (20, y_offset), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, cooldown_color, 2, cv2.LINE_AA)
            y_offset += 50 # Spacing between hands

        elevator_state = multi_verifier.get_elevator_state()
        cv2.putText(processed_frame, f"Current Floor: {elevator_state['current_floor']} | Door: {elevator_state['door']}", (20, actual_h - 90), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 150, 0), 2, cv2.LINE_AA)

        cv2.putText(processed_frame, "VisionLift AI", (20, actual_h - 60), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 200, 0), 2, cv2.LINE_AA)
        cv2.putText(processed_frame, "Multi-Hand Intent Verification Active", (20, actual_h - 30), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 200, 0), 2, cv2.LINE_AA)

        cv2.imshow(window_name, processed_frame)

        # Safely exit on 'q' or 'Q'
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == ord('Q'):
            break

    camera.stop()
    cv2.destroyAllWindows()
