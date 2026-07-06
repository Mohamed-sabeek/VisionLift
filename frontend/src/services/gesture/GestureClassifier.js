export class GestureClassifier {
  constructor() {
    this.OK_GESTURE_DISTANCE = 0.05;
    this.FINGER_EXTENSION_THRESHOLD = 0.04;
    
    this.actionMap = {
      "OK": "FLOOR_G",
      "ONE": "FLOOR_1",
      "TWO": "FLOOR_2",
      "THREE": "FLOOR_3",
      "OPEN_HAND": "OPEN_DOOR",
      "CLOSED_FIST": "CLOSE_DOOR"
    };
  }

  detectFingerStates(landmarks, handedness) {
    return {
      thumb: this._detectThumb(landmarks, handedness),
      index: this._detectFinger(landmarks, 5, 8),
      middle: this._detectFinger(landmarks, 9, 12),
      ring: this._detectFinger(landmarks, 13, 16),
      pinky: this._detectFinger(landmarks, 17, 20)
    };
  }

  _detectThumb(landmarks, handedness) {
    // Note: MediaPipe returns handedness as seen in the unmirrored image.
    // A user's Right hand appears on the Left of the image, so MediaPipe returns "Left".
    if (handedness === "Left") { // Actually the user's right hand
      return landmarks[4].x < landmarks[3].x;
    } else { // Actually the user's left hand
      return landmarks[4].x > landmarks[3].x;
    }
  }

  _detectFinger(landmarks, mcpIdx, tipIdx) {
    const pipIdx = mcpIdx + 1;
    return landmarks[tipIdx].y < landmarks[pipIdx].y;
  }

  _calculateConfidence(states, expectedStates) {
    let matchCount = 0;
    for (const finger in states) {
      if (states[finger] === expectedStates[finger]) {
        matchCount++;
      }
    }
    
    if (matchCount === 5) return 0.98;
    if (matchCount === 4) return 0.83;
    if (matchCount === 3) return 0.62;
    return 0.35;
  }

  distanceBetweenLandmarks(lm1, lm2) {
    const dx = lm1.x - lm2.x;
    const dy = lm1.y - lm2.y;
    const dz = (lm1.z || 0) - (lm2.z || 0);
    return Math.sqrt(dx*dx + dy*dy + dz*dz);
  }

  isFingerExtended(landmarks, tipIdx, pipIdx) {
    return landmarks[tipIdx].y < (landmarks[pipIdx].y - this.FINGER_EXTENSION_THRESHOLD);
  }

  isOkGesture(landmarks) {
    const dist = this.distanceBetweenLandmarks(landmarks[4], landmarks[8]);
    const mExt = this.isFingerExtended(landmarks, 12, 10);
    const rExt = this.isFingerExtended(landmarks, 16, 14);
    const pExt = this.isFingerExtended(landmarks, 20, 18);
    
    const okDetected = (dist < this.OK_GESTURE_DISTANCE) && mExt && rExt && pExt;
    return { isOk: okDetected, dist };
  }

  classify(landmarks, handedness) {
    if (!landmarks || !handedness) {
      return { gesture: "NONE", action: null, confidence: 0.0, valid: false };
    }

    const states = this.detectFingerStates(landmarks, handedness);
    const { thumb: t, index: i, middle: m, ring: r, pinky: p } = states;

    const gestures = {
      "ONE": { thumb: false, index: true, middle: false, ring: false, pinky: false },
      "TWO": { thumb: false, index: true, middle: true, ring: false, pinky: false },
      "THREE": { thumb: true, index: true, middle: false, ring: false, pinky: true },
      "OPEN_HAND": { thumb: true, index: true, middle: true, ring: true, pinky: true },
      "CLOSED_FIST": { thumb: false, index: false, middle: false, ring: false, pinky: false }
    };

    const { isOk, dist } = this.isOkGesture(landmarks);
    if (isOk) {
      const conf = Math.max(0.85, 1.0 - (dist / this.OK_GESTURE_DISTANCE));
      return { gesture: "GROUND_FLOOR", action: this.actionMap["OK"], confidence: conf, valid: true };
    }

    if (!t && i && !m && !r && !p) {
      const conf = this._calculateConfidence(states, gestures["ONE"]);
      return { gesture: "ONE", action: this.actionMap["ONE"], confidence: conf, valid: true };
    } else if (!t && i && m && !r && !p) {
      const conf = this._calculateConfidence(states, gestures["TWO"]);
      return { gesture: "TWO", action: this.actionMap["TWO"], confidence: conf, valid: true };
    } else if (t && i && !m && !r && p) {
      const conf = this._calculateConfidence(states, gestures["THREE"]);
      return { gesture: "THREE", action: this.actionMap["THREE"], confidence: conf, valid: true };
    } else if (t && i && m && r && p) {
      const conf = this._calculateConfidence(states, gestures["OPEN_HAND"]);
      return { gesture: "OPEN_HAND", action: this.actionMap["OPEN_HAND"], confidence: conf, valid: true };
    } else if (!t && !i && !m && !r && !p) {
      const conf = this._calculateConfidence(states, gestures["CLOSED_FIST"]);
      return { gesture: "CLOSED_FIST", action: this.actionMap["CLOSED_FIST"], confidence: conf, valid: true };
    }

    return { gesture: "UNKNOWN", action: null, confidence: 0.18, valid: false };
  }
}

export const gestureClassifier = new GestureClassifier();
