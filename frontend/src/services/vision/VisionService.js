import { HandLandmarker, FilesetResolver } from '@mediapipe/tasks-vision';

export class VisionService {
  constructor() {
    this.handLandmarker = null;
    this.runningMode = "VIDEO";
    this.isInitializing = false;
  }

  async initialize() {
    if (this.handLandmarker) return;
    if (this.isInitializing) {
      // wait until initialized
      while (this.isInitializing) {
        await new Promise(r => setTimeout(r, 100));
      }
      return;
    }

    this.isInitializing = true;
    try {
      const vision = await FilesetResolver.forVisionTasks(
        "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.8/wasm"
      );
      this.handLandmarker = await HandLandmarker.createFromOptions(vision, {
        baseOptions: {
          modelAssetPath: `https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task`,
          delegate: "GPU"
        },
        runningMode: this.runningMode,
        numHands: 2,
        minHandDetectionConfidence: 0.5,
        minHandPresenceConfidence: 0.5,
        minTrackingConfidence: 0.5,
      });
    } catch (error) {
      console.error("Failed to initialize VisionService:", error);
      throw error;
    } finally {
      this.isInitializing = false;
    }
  }

  detect(videoElement, timestampMs) {
    if (!this.handLandmarker) return null;
    return this.handLandmarker.detectForVideo(videoElement, timestampMs);
  }
}

export const visionService = new VisionService();
