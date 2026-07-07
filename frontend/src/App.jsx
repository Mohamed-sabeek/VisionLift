import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Video, 
  Activity, 
  Settings, 
  ArrowUp, 
  Cpu,
  Wifi,
  Database,
  History,
  Scan,
  Hand,
  Pointer,
  CheckCircle2,
  Clock,
  LayoutDashboard
} from 'lucide-react';
import { useVisionLift } from './hooks/useVisionLift';

const App = () => {
  const [showGestureGuide, setShowGestureGuide] = useState(false);
  const [activePage, setActivePage] = useState('dashboard'); // 'dashboard' or 'system'
  
  const {
    connectionStatus,
    currentFloor,
    targetFloor,
    moving,
    direction,
    doorState,
    queue,
    gesture,
    confidence,
    fps,
    handDetected,
    aiStatus,
    cameraStatus,
    activityLog,
    videoRef,
    landmarks,
    handedness
  } = useVisionLift();

  const canvasRef = React.useRef(null);

  useEffect(() => {
    if (canvasRef.current && videoRef.current) {
      const canvas = canvasRef.current;
      const video = videoRef.current;
      const ctx = canvas.getContext('2d');
      
      // Sync canvas size to video intrinsic size for 1:1 mapping
      if (video.videoWidth > 0 && video.videoHeight > 0) {
        if (canvas.width !== video.videoWidth || canvas.height !== video.videoHeight) {
          canvas.width = video.videoWidth;
          canvas.height = video.videoHeight;
        }
      }

      ctx.clearRect(0, 0, canvas.width, canvas.height);

      if (landmarks && landmarks.length > 0) {
        const connections = [
          [0,1],[1,2],[2,3],[3,4], // Thumb
          [0,5],[5,6],[6,7],[7,8], // Index
          [5,9],[9,10],[10,11],[11,12], // Middle
          [9,13],[13,14],[14,15],[15,16], // Ring
          [13,17],[0,17],[17,18],[18,19],[19,20] // Pinky & Palm
        ];
        
        landmarks.forEach((handLandmarks, handIdx) => {
          // Draw connections
          ctx.strokeStyle = handIdx === 0 ? '#00ff00' : '#ff00ff'; // Different color for second hand
          ctx.lineWidth = 2;
          
          connections.forEach(([i, j]) => {
            const pt1 = handLandmarks[i];
            const pt2 = handLandmarks[j];
            if (pt1 && pt2) {
              ctx.beginPath();
              ctx.moveTo(pt1.x * canvas.width, pt1.y * canvas.height);
              ctx.lineTo(pt2.x * canvas.width, pt2.y * canvas.height);
              ctx.stroke();
            }
          });

          // Draw points and indices
          ctx.fillStyle = '#ff0000';
          handLandmarks.forEach((pt, idx) => {
            const x = pt.x * canvas.width;
            const y = pt.y * canvas.height;
            ctx.beginPath();
            ctx.arc(x, y, 4, 0, 2 * Math.PI);
            ctx.fill();
            
            ctx.fillStyle = '#ffffff';
            ctx.font = '12px Arial';
            ctx.fillText(idx.toString(), x + 5, y - 5);
            ctx.fillStyle = '#ff0000';
          });
          
          // Draw Handedness
          if (handedness && handedness[handIdx]) {
            ctx.fillStyle = '#00ffff';
            ctx.font = '24px Arial';
            ctx.fillText(`Hand ${handIdx + 1}: ${handedness[handIdx]}`, 20, 30 + (handIdx * 30));
          }
        });
      }
    }
  }, [landmarks, handedness]);

  return (
    <div className="min-h-screen bg-background text-textMain font-sans p-3 md:p-4 lg:p-4 xl:p-5 flex flex-col gap-3 xl:gap-4 selection:bg-primary/30 relative">
      
      {/* Gesture Guide Modal */}
      <AnimatePresence>
        {showGestureGuide && (
          <motion.div 
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4" 
            onClick={() => setShowGestureGuide(false)}
          >
            <motion.div 
              initial={{ scale: 0.95, y: 20 }}
              animate={{ scale: 1, y: 0 }}
              exit={{ scale: 0.95, y: 20 }}
              className="bg-[#050816] border border-white/10 rounded-2xl shadow-2xl p-6 w-full max-w-md relative overflow-hidden"
              onClick={e => e.stopPropagation()}
            >
              <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-primary via-secondary to-success"></div>
              
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-lg font-bold flex items-center text-white tracking-wide">
                  <Hand className="w-5 h-5 mr-3 text-warning" />
                  GESTURE GUIDE
                </h2>
                <button 
                  onClick={() => setShowGestureGuide(false)} 
                  className="w-8 h-8 flex items-center justify-center rounded-full bg-white/5 hover:bg-white/10 text-white transition-colors"
                >
                  ✕
                </button>
              </div>
              
              <div className="space-y-3">
                <GestureRow icon={<span className="text-xl leading-none" role="img" aria-label="OK Sign">👌</span>} action="Ground Floor (G)" />
                <GestureRow icon={<span className="text-xl leading-none" role="img" aria-label="One Finger">☝️</span>} action="1st Floor" />
                <GestureRow icon={<span className="text-xl leading-none" role="img" aria-label="Victory Sign">✌️</span>} action="2nd Floor" />
                <GestureRow icon={<span className="text-xl leading-none" role="img" aria-label="I Love You Sign">🤟</span>} action="3rd Floor" />
                <GestureRow icon={<span className="text-xl leading-none" role="img" aria-label="Open Palm">🖐️</span>} action="Open Door" />
                <GestureRow icon={<span className="text-xl leading-none" role="img" aria-label="Closed Fist">✊</span>} action="Close Door" />
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Top Navigation */}
      <motion.header 
        initial={{ y: -20, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ duration: 0.6, ease: "easeOut" }}
        className="flex-none flex flex-col md:flex-row justify-between items-start md:items-center glass-card p-3 xl:p-4 gap-3"
      >
        <div className="flex items-center gap-3 xl:gap-4">
          <div className="relative flex items-center justify-center w-9 h-9 xl:w-10 xl:h-10 rounded-lg bg-primary/10 border border-primary/30 shadow-glow-primary cursor-pointer" onClick={() => setActivePage('dashboard')}>
            <Scan className="w-4 h-4 xl:w-5 xl:h-5 text-primary" />
          </div>
          <div>
            <h1 className="text-xl xl:text-2xl font-bold tracking-tight text-white neon-text-primary leading-none cursor-pointer" onClick={() => setActivePage('dashboard')}>
              VisionLift
            </h1>
            <p className="text-textMuted mt-1 font-medium tracking-wide text-[10px] xl:text-xs">AI Powered Touchless Elevator Control</p>
          </div>
        </div>
        
        <div className="flex items-center space-x-2 md:space-x-3 flex-wrap gap-y-2">
          {/* Navigation Buttons */}
          <button 
            onClick={() => setActivePage('dashboard')}
            className={`flex items-center space-x-2 px-3 xl:px-4 py-1.5 xl:py-2 rounded-full border transition-colors shadow-lg ${activePage === 'dashboard' ? 'bg-primary/20 border-primary/50 text-primary' : 'bg-white/5 border-white/10 hover:bg-white/10 text-white'}`}
          >
            <LayoutDashboard className="w-3.5 h-3.5 xl:w-4 xl:h-4" />
            <span className="font-semibold tracking-wider text-[10px] xl:text-xs">DASHBOARD</span>
          </button>
          
          <button 
            onClick={() => setActivePage('system')}
            className={`flex items-center space-x-2 px-3 xl:px-4 py-1.5 xl:py-2 rounded-full border transition-colors shadow-lg ${activePage === 'system' ? 'bg-primary/20 border-primary/50 text-primary' : 'bg-white/5 border-white/10 hover:bg-white/10 text-white'}`}
          >
            <Settings className="w-3.5 h-3.5 xl:w-4 xl:h-4" />
            <span className="font-semibold tracking-wider text-[10px] xl:text-xs">SYSTEM LOGS</span>
          </button>

          <button 
            onClick={() => setShowGestureGuide(true)}
            className="flex items-center space-x-2 bg-white/5 hover:bg-white/10 px-3 xl:px-4 py-1.5 xl:py-2 rounded-full border border-white/10 transition-colors shadow-lg group"
          >
            <Hand className="w-3.5 h-3.5 xl:w-4 xl:h-4 text-warning group-hover:scale-110 transition-transform" />
            <span className="font-semibold tracking-wider text-[10px] xl:text-xs text-white">GESTURES</span>
          </button>

          <div className="flex items-center space-x-2.5 bg-white/5 px-3 xl:px-4 py-1.5 xl:py-2 rounded-full border border-white/10 shadow-lg ml-2">
            <div className="relative flex items-center justify-center">
              {connectionStatus === 'connected' ? (
                <>
                  <div className="w-2 h-2 bg-success rounded-full absolute animate-ping opacity-75"></div>
                  <div className="w-2 h-2 bg-success rounded-full relative shadow-glow-success"></div>
                </>
              ) : connectionStatus === 'connecting' ? (
                <div className="w-2 h-2 bg-warning rounded-full relative shadow-glow-warning animate-pulse"></div>
              ) : (
                <div className="w-2 h-2 bg-danger rounded-full relative shadow-glow-danger"></div>
              )}
            </div>
            <span className={`font-semibold tracking-wider text-[10px] xl:text-xs hidden sm:inline-block ${
              connectionStatus === 'connected' ? 'text-success' : 
              connectionStatus === 'connecting' ? 'text-warning' : 'text-danger'
            }`}>
              {connectionStatus === 'connected' ? 'CONNECTED' : 
               connectionStatus === 'connecting' ? 'CONNECTING...' : 'DISCONNECTED'}
            </span>
          </div>
        </div>
      </motion.header>

      {/* Main Content Area */}
      <AnimatePresence mode="wait">
        {activePage === 'dashboard' ? (
          <motion.div 
            key="dashboard"
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            transition={{ duration: 0.4 }}
            className="grid grid-cols-1 xl:grid-cols-12 gap-3 xl:gap-4 flex-grow"
          >
            {/* LEFT PANEL: Animated Elevator */}
            <div className="xl:col-span-4 flex flex-col">
              <motion.div className="glass-card p-4 xl:p-5 flex-grow flex flex-col relative overflow-hidden">
                <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-48 h-48 bg-primary/10 rounded-full blur-[80px] pointer-events-none"></div>

                <div className="flex items-center justify-between mb-2 xl:mb-4 z-10 flex-none">
                  <h2 className="text-sm xl:text-base font-bold flex items-center text-white tracking-wide">
                    <ArrowUp className="w-4 h-4 mr-2 text-primary" />
                    ELEVATOR SHAFT
                  </h2>
                </div>
                
                <div className="relative flex-grow flex justify-center items-center z-10 py-4 min-h-[360px]">
                  <div className="relative w-full max-w-[260px] h-[360px] flex justify-end">
                    
                    {/* Vertical Floor Indicator */}
                    <div className="absolute left-0 top-0 bottom-0 w-24">
                      {[
                        { level: '3', top: 45 },
                        { level: '2', top: 135 },
                        { level: '1', top: 225 },
                        { level: 'G', top: 315 }
                      ].map((floor) => (
                        <div 
                          key={floor.level} 
                          className="absolute w-full flex items-center group cursor-default"
                          style={{ top: `${floor.top}px`, transform: 'translateY(-50%)' }}
                        >
                          <span className={`w-8 border-t-2 mr-3 transition-all duration-300 ${currentFloor === floor.level ? 'border-primary shadow-glow-primary' : 'border-white/10 group-hover:border-white/30'}`}></span>
                          <span className={`text-base xl:text-lg font-bold transition-all duration-300 ${currentFloor === floor.level ? 'text-primary neon-text-primary' : 'text-textMuted group-hover:text-white'}`}>
                            {floor.level}
                          </span>
                        </div>
                      ))}
                    </div>
                    
                    {/* Elevator Shaft */}
                    <div className="w-36 xl:w-40 border-x-2 border-white/5 relative h-[360px] bg-black/20 rounded-xl overflow-hidden shadow-inner">
                      <div className="absolute inset-0 flex justify-center">
                        <div className="w-px h-full bg-white/5"></div>
                      </div>

                      {/* Animated Cabin */}
                      <motion.div 
                        className="absolute w-[90%] left-[5%] h-[90px] bg-gradient-to-b from-slate-700 to-slate-900 border-2 border-primary/50 rounded-md shadow-glow-primary flex flex-col items-center justify-center z-10 overflow-hidden"
                        style={{ top: 0 }}
                        initial={false}
                        animate={{ 
                          y: currentFloor === '3' ? 0 : 
                             currentFloor === '2' ? 90 : 
                             currentFloor === '1' ? 180 : 270 
                        }}
                        transition={{ type: "spring", stiffness: 60, damping: 20, mass: 1.5 }}
                      >
                        <div className="absolute inset-0 bg-gradient-to-tr from-transparent via-white/5 to-transparent skew-x-12 translate-x-3 pointer-events-none z-20"></div>
                        <div className="absolute top-2 w-12 h-4 bg-black/80 rounded border border-white/10 flex items-center justify-center z-10">
                          <span className="text-primary text-[9px] font-mono font-bold">{currentFloor}</span>
                        </div>
                        <div className="absolute inset-x-0 bottom-0 top-8 flex z-0">
                          <motion.div 
                            className="w-1/2 h-full bg-slate-800 border-r border-slate-950 shadow-inner"
                            animate={{ x: (doorState === 'OPEN' || doorState === 'OPENING') ? '-90%' : '0%' }}
                            transition={{ duration: 1.5, ease: "easeInOut" }}
                          />
                          <motion.div 
                            className="w-1/2 h-full bg-slate-800 border-l border-slate-950 shadow-inner"
                            animate={{ x: (doorState === 'OPEN' || doorState === 'OPENING') ? '90%' : '0%' }}
                            transition={{ duration: 1.5, ease: "easeInOut" }}
                          />
                        </div>
                      </motion.div>
                    </div>
                  </div>
                </div>

                {/* Status Cards - Integrated into the bottom of the Elevator panel */}
                <div className="grid grid-cols-2 gap-2 xl:gap-3 flex-none mt-2 xl:mt-4 pt-4 border-t border-white/5 z-10">
                  <StatusCard label="Current Floor" value={currentFloor} icon={<Clock className="w-3 h-3 text-primary" />} />
                  <StatusCard label="Destination" value={targetFloor} />
                  <StatusCard label="Status" value={moving ? 'Moving' : doorState} highlight={moving || doorState !== 'CLOSED'} />
                  <StatusCard label="Direction" value={direction} icon={<ArrowUp className={`w-3 h-3 ${direction === 'UP' ? 'text-primary' : direction === 'DOWN' ? 'text-primary rotate-180' : 'text-textMuted'}`} />} />
                </div>
              </motion.div>
            </div>

            {/* RIGHT PANEL: Live AI Camera Feed (Full Height) */}
            <div className="xl:col-span-8 flex flex-col">
              <motion.div className="glass-card p-4 xl:p-5 flex-grow flex flex-col relative overflow-hidden">
                <div className="flex items-center justify-between mb-3 xl:mb-4 flex-none">
                  <h2 className="text-sm xl:text-base font-bold flex items-center text-white tracking-wide">
                    <Video className="w-4 h-4 mr-2 text-secondary" />
                    LIVE CAMERA FEED
                  </h2>
                  <div className="flex items-center space-x-1.5 bg-secondary/10 px-3 py-1 rounded-full border border-secondary/30">
                    <div className={`w-1.5 h-1.5 rounded-full ${cameraStatus === 'connected' ? 'bg-secondary animate-pulse' : 'bg-danger'}`}></div>
                    <span className={`text-[9px] xl:text-[10px] font-bold tracking-wider ${cameraStatus === 'connected' ? 'text-secondary' : 'text-danger'}`}>
                      {cameraStatus === 'connected' ? 'CAMERA ACTIVE' : 'CAMERA OFFLINE'}
                    </span>
                  </div>
                </div>
                
                {/* Webcam Container */}
                <div className="flex-grow bg-black/60 rounded-xl border border-white/10 relative overflow-hidden flex flex-col shadow-2xl min-h-[300px]">
                  
                  {/* Corner Tracking Brackets */}
                  <div className="absolute top-4 left-4 w-6 h-6 xl:w-8 xl:h-8 border-t-2 border-l-2 border-secondary/50 rounded-tl-lg"></div>
                  <div className="absolute top-4 right-4 w-6 h-6 xl:w-8 xl:h-8 border-t-2 border-r-2 border-secondary/50 rounded-tr-lg"></div>
                  <div className="absolute bottom-4 left-4 w-6 h-6 xl:w-8 xl:h-8 border-b-2 border-l-2 border-secondary/50 rounded-bl-lg"></div>
                  <div className="absolute bottom-4 right-4 w-6 h-6 xl:w-8 xl:h-8 border-b-2 border-r-2 border-secondary/50 rounded-br-lg"></div>
                  
                  {/* Grid overlay */}
                  <div className="absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.03)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.03)_1px,transparent_1px)] bg-[size:30px_30px]"></div>
                  
                  {/* Animated Scanning Line */}
                  <motion.div 
                    className="absolute left-0 right-0 h-0.5 bg-secondary shadow-glow-secondary opacity-50 z-20"
                    animate={{ top: ['0%', '100%', '0%'] }}
                    transition={{ duration: 4, repeat: Infinity, ease: "linear" }}
                  ></motion.div>

                  <div className="flex-grow flex items-center justify-center z-10 w-full h-full absolute inset-0 overflow-hidden" style={{ borderRadius: 'inherit' }}>
                    <video 
                      ref={videoRef} 
                      className={`w-full h-full object-cover block ${cameraStatus === 'connected' ? 'opacity-100' : 'opacity-0 absolute'}`} 
                      style={{ borderRadius: 'inherit' }}
                      playsInline 
                      muted 
                    />
                    <canvas 
                      ref={canvasRef}
                      className="w-full h-full object-cover block absolute inset-0 pointer-events-none z-10"
                      style={{ transform: 'scaleX(-1)', borderRadius: 'inherit' }}
                    />
                    {cameraStatus !== 'connected' && (
                      <div className="text-center">
                        <Scan className="w-10 h-10 xl:w-12 xl:h-12 text-secondary/30 mx-auto mb-2 xl:mb-3 animate-pulse" />
                        <p className="text-textMuted font-medium tracking-widest text-[10px] xl:text-xs">
                          {cameraStatus === 'error' ? 'CAMERA PERMISSION DENIED' : 'INITIALIZING BROWSER CAMERA...'}
                        </p>
                      </div>
                    )}
                  </div>
                  
                  {/* HUD Elements */}
                  <div className="absolute bottom-3 left-3 right-3 xl:bottom-4 xl:left-4 xl:right-4 z-20 flex justify-between items-end pointer-events-none">
                    <div className="bg-black/50 backdrop-blur-md border border-white/10 p-2 rounded flex items-center space-x-2">
                      <Activity className="w-3 h-3 text-primary" />
                      <span className="text-[9px] xl:text-[10px] font-mono text-primary">FPS: {fps}</span>
                    </div>
                    <div className="bg-black/50 backdrop-blur-md border border-white/10 p-2 rounded flex items-center space-x-2">
                      <CheckCircle2 className={`w-3 h-3 ${handDetected ? 'text-success' : 'text-textMuted'}`} />
                      <span className={`text-[9px] xl:text-[10px] font-mono ${handDetected ? 'text-success' : 'text-textMuted'}`}>
                        {handDetected ? 'HAND TRACKED' : 'WAITING'}
                      </span>
                    </div>
                  </div>
                </div>

                {/* AI Data Cards Below Webcam */}
                <div className="grid grid-cols-2 md:grid-cols-5 gap-2 xl:gap-3 mt-3 xl:mt-4 flex-none">
                  <AiDataCard label="Detected Gesture" value={gesture} active={gesture !== 'NONE' && gesture !== 'UNKNOWN'} />
                  <AiDataCard label="Confidence" value={`${Math.round(confidence * 100)}%`} />
                  <AiDataCard label="Queue Size" value={queue.length.toString()} />
                  <AiDataCard 
                    label="Current Queue" 
                    value={
                      queue.length > 0 ? (
                        <span className="inline-flex items-center">
                          <span className="text-primary neon-text-primary">{queue[0] === 0 ? 'G' : queue[0]}</span>
                          {queue.slice(1, 5).map((f, i) => (
                            <span key={i} className="text-white ml-1.5 opacity-90">→ {f === 0 ? 'G' : f}</span>
                          ))}
                          {queue.length > 5 && <span className="text-textMuted ml-1.5 text-xs xl:text-sm font-semibold">(+{queue.length - 5})</span>}
                        </span>
                      ) : 'Empty'
                    } 
                  />
                  <AiDataCard label="AI Status" value={aiStatus === 'running' ? 'Active' : 'Offline'} active={aiStatus === 'running'} />
                </div>
              </motion.div>
            </div>
          </motion.div>
        ) : (
          <motion.div 
            key="system"
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: 20 }}
            transition={{ duration: 0.4 }}
            className="grid grid-cols-1 xl:grid-cols-2 gap-3 xl:gap-4 flex-grow"
          >
            {/* System Modules Page */}
            <div className="glass-card p-6 xl:p-8 flex flex-col">
              <h2 className="text-lg xl:text-xl font-bold flex items-center mb-6 text-white tracking-wide">
                <Settings className="w-5 h-5 xl:w-6 xl:h-6 mr-3 text-danger" />
                SYSTEM MODULES & MICROSERVICES
              </h2>
              <div className="space-y-4">
                <SystemStatusRow label="Browser Camera" icon={<Video className="w-5 h-5" />} status={cameraStatus === 'connected' ? 'Online' : 'Offline'} active={cameraStatus === 'connected'} large />
                <SystemStatusRow label="MediaPipe" icon={<Scan className="w-5 h-5" />} status={aiStatus === 'running' ? 'Online' : 'Waiting'} active={aiStatus === 'running'} large />
                <SystemStatusRow label="Gesture Recognition" icon={<Cpu className="w-5 h-5" />} status={aiStatus === 'running' ? 'Online' : 'Waiting'} active={aiStatus === 'running'} large />
                <SystemStatusRow label="Intent Verification" icon={<CheckCircle2 className="w-5 h-5" />} status={aiStatus === 'running' ? 'Online' : 'Waiting'} active={aiStatus === 'running'} large />
                <SystemStatusRow label="WebSocket Connected" icon={<Wifi className="w-5 h-5" />} status={connectionStatus === 'connected' ? 'Connected' : 'Disconnected'} active={connectionStatus === 'connected'} large />
                <SystemStatusRow label="Backend Connected" icon={<Database className="w-5 h-5" />} status={connectionStatus === 'connected' ? 'Online' : 'Offline'} active={connectionStatus === 'connected'} large />
                <SystemStatusRow label="Elevator Engine" icon={<Settings className="w-5 h-5" />} status={connectionStatus === 'connected' ? 'Online' : 'Offline'} active={connectionStatus === 'connected'} large />
                <SystemStatusRow label="Queue Manager" icon={<History className="w-5 h-5" />} status={connectionStatus === 'connected' ? 'Online' : 'Offline'} active={connectionStatus === 'connected'} large />
              </div>
            </div>

            {/* Activity Timeline Page */}
            <div className="glass-card p-6 xl:p-8 flex flex-col overflow-hidden">
              <h2 className="text-lg xl:text-xl font-bold flex items-center mb-6 text-white tracking-wide flex-none">
                <History className="w-5 h-5 xl:w-6 xl:h-6 mr-3 text-primary" />
                AI ACTIVITY LOG
              </h2>
              
              {activityLog.length === 0 ? (
                <div className="flex-grow flex flex-col justify-center items-center opacity-50 space-y-4">
                  <History className="w-16 h-16 xl:w-20 xl:h-20 text-textMuted mb-2" />
                  <p className="text-textMuted font-medium text-sm xl:text-base text-center">No recent activity detected.</p>
                  <p className="text-white/30 text-xs text-center max-w-[250px]">The timeline is currently empty. Perform a physical hand gesture in front of the camera to begin logging commands.</p>
                </div>
              ) : (
                <div className="flex-grow overflow-y-auto pr-2 space-y-3 custom-scrollbar">
                  {activityLog.map((log) => {
                    let colorClass = "text-white bg-white/5 border-white/10";
                    let dotClass = "bg-white shadow-glow-white";
                    
                    if (log.category === 'success') { colorClass = "text-success bg-success/10 border-success/20"; dotClass = "bg-success shadow-[0_0_8px_#22c55e]"; }
                    else if (log.category === 'system') { colorClass = "text-primary bg-primary/10 border-primary/20"; dotClass = "bg-primary shadow-[0_0_8px_#3b82f6]"; }
                    else if (log.category === 'gesture') { colorClass = "text-warning bg-warning/10 border-warning/20"; dotClass = "bg-warning shadow-[0_0_8px_#f59e0b]"; }
                    else if (log.category === 'elevator') { colorClass = "text-[#a855f7] bg-[#a855f7]/10 border-[#a855f7]/20"; dotClass = "bg-[#a855f7] shadow-[0_0_8px_#a855f7]"; }
                    else if (log.category === 'error') { colorClass = "text-danger bg-danger/10 border-danger/20"; dotClass = "bg-danger shadow-[0_0_8px_#ef4444]"; }

                    return (
                    <div key={log.id} className={`border rounded-lg p-3 flex items-start ${colorClass}`}>
                      <div className={`w-2 h-2 mt-1.5 rounded-full mr-3 flex-none ${dotClass}`}></div>
                      <div>
                        <p className="font-medium text-sm">{log.message}</p>
                        <p className="opacity-70 text-[10px] mt-1">{log.time}</p>
                      </div>
                    </div>
                  )})}
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

const StatusCard = ({ label, value, highlight, icon }) => (
  <motion.div 
    whileHover={{ y: -2 }}
    className={`bg-black/20 rounded-lg p-3 xl:p-4 flex flex-col justify-center border transition-all ${highlight ? 'border-primary/30 shadow-[0_0_15px_rgba(79,140,255,0.15)]' : 'border-white/5'}`}
  >
    <div className="flex items-center justify-between mb-1.5 xl:mb-2">
      <span className="text-textMuted text-[9px] xl:text-[10px] font-bold tracking-widest uppercase">{label}</span>
      {icon}
    </div>
    <span className={`text-sm xl:text-base font-bold ${highlight ? 'text-primary neon-text-primary' : 'text-white'}`}>{value}</span>
  </motion.div>
);

const AiDataCard = ({ label, value, active }) => (
  <motion.div 
    whileHover={{ y: -2, backgroundColor: 'rgba(255,255,255,0.08)' }}
    className="bg-white/5 border border-white/10 rounded-lg p-2.5 xl:p-3 transition-all duration-300 relative overflow-hidden"
  >
    {active && <div className="absolute top-0 left-0 w-full h-0.5 bg-secondary shadow-glow-secondary"></div>}
    <span className="block text-textMuted text-[9px] xl:text-[10px] font-bold tracking-widest uppercase mb-0.5">{label}</span>
    <span className={`block truncate text-base xl:text-lg font-bold ${active ? 'text-secondary neon-text-secondary' : 'text-white'}`}>{value}</span>
  </motion.div>
);

const GestureRow = ({ icon, action }) => (
  <motion.div 
    whileHover={{ x: 4, backgroundColor: 'rgba(255,255,255,0.1)' }}
    className="flex items-center justify-between p-3 bg-white/5 rounded-xl border border-white/5 cursor-pointer transition-all duration-300 group"
  >
    <div className="flex items-center">
      <div className="flex items-center justify-center w-10 h-10 bg-black/40 rounded-lg mr-4 border border-white/10 group-hover:border-primary/50 group-hover:shadow-glow-primary transition-all duration-300">
        <div className="group-hover:scale-110 transition-transform">{icon}</div>
      </div>
      <span className="font-bold text-sm text-white tracking-wide">{action}</span>
    </div>
    <div className="w-8 h-8 rounded-full bg-white/5 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
      <ArrowUp className="w-3.5 h-3.5 text-primary rotate-45" />
    </div>
  </motion.div>
);

const SystemStatusRow = ({ label, icon, status, active, large }) => (
  <div className={`flex items-center justify-between bg-white/5 rounded-xl border border-white/5 ${large ? 'p-4' : 'p-2 xl:p-2.5'}`}>
    <div className="flex items-center space-x-3">
      <div className={`rounded-lg ${large ? 'p-2.5' : 'p-1.5'} ${active ? 'bg-success/10 text-success' : 'bg-warning/10 text-warning'}`}>
        {icon}
      </div>
      <span className={`text-white font-medium tracking-wide ${large ? 'text-sm xl:text-base' : 'text-xs xl:text-sm'}`}>{label}</span>
    </div>
    <div className={`flex items-center bg-black/40 rounded-full border border-white/5 ${large ? 'px-4 py-1.5' : 'px-2.5 py-1'}`}>
      <div className={`rounded-full mr-2 ${large ? 'w-2 h-2' : 'w-1.5 h-1.5'} ${active ? 'bg-success shadow-glow-success' : 'bg-warning shadow-glow-warning'}`}></div>
      <span className={`font-bold tracking-wider ${large ? 'text-[10px] xl:text-xs' : 'text-[9px] xl:text-[10px]'} ${active ? 'text-success' : 'text-warning'}`}>{status}</span>
    </div>
  </div>
);

export default App;
