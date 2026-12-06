
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import './index.css'
import './App.css'

import App from './App.jsx'

// Chargée en dernier : harmonise les pages qui gardent leurs propres styles.
import './styles/refonte.css'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
)

