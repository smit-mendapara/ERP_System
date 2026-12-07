import React from 'react'
import { RouterProvider } from 'react-router-dom'
import { Toaster } from 'sonner'
import { AppProviders } from '../providers'
import { router } from '../router'

export function App() {
  return (
    <AppProviders>
      <Toaster position="top-right" richColors closeButton duration={3000} />
      <RouterProvider router={router} />
    </AppProviders>
  )
}

export default App

