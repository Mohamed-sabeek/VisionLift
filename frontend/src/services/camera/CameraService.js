export class CameraService {
  constructor() {
    this.stream = null;
    this.videoElement = null;
    this.subscribers = new Set();
  }

  async start(videoRef) {
    if (this.stream) return this.stream;
    try {
      this.stream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: 1280 },
          height: { ideal: 720 },
          facingMode: "user"
        },
        audio: false
      });
      if (videoRef && videoRef.current) {
        this.videoElement = videoRef.current;
        this.videoElement.srcObject = this.stream;
        // Important: mirror the video for better UX
        this.videoElement.style.transform = "scaleX(-1)";
        await this.videoElement.play();
      }
      this.notify({ status: 'connected' });
      return this.stream;
    } catch (err) {
      console.error("CameraService Error:", err);
      this.notify({ status: 'error', error: err });
      throw err;
    }
  }

  stop() {
    if (this.stream) {
      this.stream.getTracks().forEach(track => track.stop());
      this.stream = null;
      if (this.videoElement) {
        this.videoElement.srcObject = null;
        this.videoElement = null;
      }
      this.notify({ status: 'disconnected' });
    }
  }

  subscribe(callback) {
    this.subscribers.add(callback);
    return () => this.subscribers.delete(callback);
  }

  notify(data) {
    this.subscribers.forEach(cb => cb(data));
  }
}

export const cameraService = new CameraService();
