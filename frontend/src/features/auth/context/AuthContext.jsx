import React, { createContext, useContext, useState, useEffect, useCallback } from 'react'
import authApi from '../api/authApi'
import { queryClient } from '@/providers/queryClient'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [roles, setRoles] = useState([])
  const [isLoading, setIsLoading] = useState(true)

  const checkAuthStatus = useCallback(async () => {
    try {
      const data = await authApi.getMe()
      setUser(data)
      setRoles(data.roles || [])
    } catch (err) {
      // 401 means no active session, which is normal for unauthenticated state
      queryClient.clear()
      setUser(null)
      setRoles([])
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    checkAuthStatus()
  }, [checkAuthStatus])

  const login = async (credentials) => {
    // 1. Clear any prior user's cached queries immediately
    queryClient.clear()

    // 2. Ensure CSRF cookie is fresh before posting credentials
    try {
      await authApi.getCsrfToken()
    } catch (err) {
      // Proceed even if csrf init fails, standard cookie may already exist
    }

    // 3. Perform login request
    const userData = await authApi.login(credentials)
    setUser(userData)
    setRoles(userData.roles || [])
    return userData
  }

  const logout = async () => {
    try {
      sessionStorage.setItem('just_logged_out', '1')
      await authApi.logout()
    } finally {
      queryClient.clear()
      sessionStorage.setItem('just_logged_out', '1')
      setUser(null)
      setRoles([])
    }
  }

  const hasRole = useCallback((roleName) => {
    return roles.includes(roleName)
  }, [roles])

  const isSchoolAdmin = roles.includes('School Admin') || roles.includes('Admin')
  const isAuthenticated = Boolean(user)

  const value = {
    user,
    roles,
    isAuthenticated,
    isLoading,
    isSchoolAdmin,
    hasRole,
    login,
    logout,
    checkAuthStatus,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}

export default AuthContext

