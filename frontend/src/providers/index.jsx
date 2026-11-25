import React from 'react'
import { QueryProvider } from './QueryProvider'
import { AuthProvider } from '../features/auth/context/AuthContext'
import { ChildProvider } from '../features/auth/context/ChildContext'

export function AppProviders({ children }) {
  return (
    <QueryProvider>
      <AuthProvider>
        <ChildProvider>
          {children}
        </ChildProvider>
      </AuthProvider>
    </QueryProvider>
  )
}

export default AppProviders
