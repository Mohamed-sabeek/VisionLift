"""
Camera module for VisionLift Backend.
Provides a reusable Camera class for capturing video frames using OpenCV.
"""

import time
import logging
from typing import Tuple, Optional

import cv2
import numpy as np

# Allow direct execution testing by adding project root to sys.path
try:
    from app.config import CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT, TARGET_FPS
except ImportError:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from app.config import CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT, TARGET_FPS

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class Camera:
    """
    A reusable Camera class to handle webcam operations via OpenCV.
    """

    def __init__(self, camera_index: int = CAMERA_INDEX, width: int = FRAME_WIDTH, height: int = FRAME_HEIGHT, fps: int = TARGET_FPS):
        """
        Initialize the Camera instance.
        """
        self.camera_index = camera_index
        self.width = width
        self.height = height
        self.fps = fps
        self.cap: Optional[cv2.VideoCapture] = None

    def start(self) -> None:
        """
        Open the webcam and set the requested resolution and FPS.
        """
        logger.info(f"Starting camera at index {self.camera_index}...")
        self.cap = cv2.VideoCapture(self.camera_index)

        if not self.cap.isOpened():
            logger.error("Unable to access webcam.")
            raise RuntimeError("Unable to access webcam.")

        # Set resolution
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        
        # Set FPS if supported by the camera
        self.cap.set(cv2.CAP_PROP_FPS, self.fps)

        # Read back actual resolution to confirm settings
        actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        logger.info("Camera connected.")
        logger.info(f"Resolution set to {actual_width}x{actual_height}")

    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        """
        Read the current frame from the webcam.
        
        Returns:
            Tuple[bool, Optional[np.ndarray]]: (success_flag, frame)
        """
        if not self.is_open():
            logger.warning("Attempted to read from an unopened camera.")
            return False, None

        success, frame = self.cap.read()
        if not success:
            logger.warning("Failed to grab frame.")
            return False, None
            
        return True, frame

    def stop(self) -> None:
        """
        Release the webcam safely.
        """
        if self.is_open():
            self.cap.release()
            logger.info("Camera stopped.")

    def is_open(self) -> bool:
        """
        Check if the camera is currently active.
        """
        return self.cap is not None and self.cap.isOpened()


if __name__ == "__main__":
    # Test Mode implementation
    camera = Camera()
    
    try:
        camera.start()
    except RuntimeError as e:
        print(f"Error: {e}")
        exit(1)

    window_name = "VisionLift Camera Test"
    prev_time = time.time()
    
    while True:
        success, frame = camera.read()
        if not success or frame is None:
            break

        # Calculate FPS
        current_time = time.time()
        fps_calc = int(1 / (current_time - prev_time)) if current_time > prev_time else 0
        prev_time = current_time

        actual_w = int(camera.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_h = int(camera.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        # Overlays
        # Top Left: FPS
        cv2.putText(frame, f"FPS : {fps_calc}", (20, 40), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2, cv2.LINE_AA)
        
        # Top Left: Resolution
        cv2.putText(frame, f"Resolution : {actual_w}x{actual_h}", (20, 80), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2, cv2.LINE_AA)
                    
        # Bottom Left: Module Info
        cv2.putText(frame, "VisionLift Camera Module", (20, actual_h - 30), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 200, 0), 2, cv2.LINE_AA)

        cv2.imshow(window_name, frame)

        # Safely exit on 'q' or 'Q'
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == ord('Q'):
            break

    camera.stop()
    cv2.destroyAllWindows()
