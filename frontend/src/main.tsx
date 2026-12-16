import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { MantineProvider } from '@mantine/core'
import '@mantine/core/styles.css'
import '@mantine/dates/styles.css'
import './index.css'
import App from './App.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <MantineProvider
      forceColorScheme="light"
      theme={{
        primaryColor: 'teal',
        fontFamily: 'DM Sans, sans-serif',
        defaultRadius: 'md',
      }}
    >
      <App />
    </MantineProvider>
  </StrictMode>,
)
