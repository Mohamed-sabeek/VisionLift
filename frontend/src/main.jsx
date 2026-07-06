import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'
import { VisionLiftProvider } from './contexts/VisionLiftContext.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <VisionLiftProvider>
      <App />
    </VisionLiftProvider>
  </StrictMode>,
)
