export class IntentVerifier {
  constructor() {
    this.stabilityTimeMs = 400; // 0.4 seconds
    this.cooldownTimeMs = 300; // 0.3 seconds

    this.currentState = "WAITING";
    this.currentGesture = null;
    this.trackingAction = null;
    this.gestureStartTime = 0;
    
    this.lastVerifiedGesture = null;
    this.lastCommandTime = 0;
  }

  startGestureTimer(gesture, action) {
    this.currentGesture = gesture;
    this.trackingAction = action;
    this.gestureStartTime = performance.now();
    this.currentState = "DETECTING";
  }

  resetGestureTimer() {
    this.currentState = "WAITING";
    this.currentGesture = null;
    this.trackingAction = null;
    this.gestureStartTime = 0;
    this.lastVerifiedGesture = null;
  }

  isGestureStable(gesture) {
    if (!this.currentGesture || gesture !== this.currentGesture) return false;
    
    const elapsed = performance.now() - this.gestureStartTime;
    if (elapsed >= this.stabilityTimeMs) {
      if (this.currentState !== "VERIFYING" && this.currentState !== "CONFIRMED") {
        this.currentState = "VERIFYING";
      }
      return true;
    }
    return false;
  }

  isCooldownActive() {
    return (performance.now() - this.lastCommandTime) < this.cooldownTimeMs;
  }

  checkElevatorState(action, elevatorState) {
    const floorMap = { "FLOOR_1": "1", "FLOOR_2": "2", "FLOOR_3": "3", "FLOOR_G": "G" };
    
    // REMOVED: if (elevatorState.moving) { return false; } to allow queueing while moving
    
    if (floorMap[action]) {
      const targetFloor = floorMap[action];
      if (targetFloor === String(elevatorState.currentFloor)) {
        return { valid: false, reason: "Floor Already Selected" };
      }
    }
    
    if (action === "OPEN_DOOR" && (elevatorState.door === "open" || elevatorState.door === "OPEN")) {
      return { valid: false, reason: "Door Already Open" };
    }
    
    if (action === "CLOSE_DOOR" && (elevatorState.door === "closed" || elevatorState.door === "CLOSED")) {
      return { valid: false, reason: "Door Already Closed" };
    }
    
    return { valid: true, reason: "Valid State" };
  }

  approveCommand(action) {
    this.lastVerifiedGesture = action;
    this.lastCommandTime = performance.now();
    this.currentState = "CONFIRMED";
    
    return {
      approved: true,
      command: action,
      reason: "Command Approved",
      timestamp: new Date().toISOString()
    };
  }

  verify(prediction, elevatorState) {
    if (!prediction.valid || prediction.gesture === "NONE" || prediction.gesture === "UNKNOWN") {
      this.resetGestureTimer();
      return { approved: false, command: null, reason: "Gesture Not Present", timestamp: new Date().toISOString() };
    }

    if (prediction.gesture !== this.currentGesture) {
      this.startGestureTimer(prediction.gesture, prediction.action);
      return { approved: false, command: null, reason: "Detecting Gesture", timestamp: new Date().toISOString() };
    }

    if (!this.isGestureStable(prediction.gesture)) {
      return { approved: false, command: null, reason: "Gesture Not Stable", timestamp: new Date().toISOString() };
    }

    const action = this.trackingAction;
    if (!action) {
      this.resetGestureTimer();
      return { approved: false, command: null, reason: "Invalid Action", timestamp: new Date().toISOString() };
    }

    const cooldownActive = this.isCooldownActive();
    const isDup = (action === this.lastVerifiedGesture);
    const { valid: isValidState, reason: stateReason } = this.checkElevatorState(action, elevatorState);

    const approved = !cooldownActive && !isDup && isValidState;

    if (!approved) {
      const reason = cooldownActive ? "Cooldown Active" : (isDup ? "Duplicate Command Ignored" : stateReason);
      return { approved: false, command: null, reason, timestamp: new Date().toISOString() };
    }

    return this.approveCommand(action);
  }
}

export const intentVerifier = new IntentVerifier();
