import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { BrandingProvider } from './BrandingProvider.tsx'
import { RuntimeConfigGate } from './RuntimeConfigGate.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <RuntimeConfigGate>
      <BrandingProvider>
        <App />
      </BrandingProvider>
    </RuntimeConfigGate>
  </StrictMode>,
)
