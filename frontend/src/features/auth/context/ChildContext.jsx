import { createContext, useContext, useState, useEffect } from 'react'
import { useAuth } from './AuthContext'

const ChildContext = createContext(null)

const STORAGE_KEY = 'erp_selected_child_id'

export function ChildProvider({ children }) {
  const { user, isAuthenticated } = useAuth()
  const portalChildren = user?.portal_children || []
  const [selectedChildId, setSelectedChildIdState] = useState(() => {
    try {
      return sessionStorage.getItem(STORAGE_KEY) || ''
    } catch {
      return ''
    }
  })

  // Keep selectedChildId valid when user/children load or change
  useEffect(() => {
    if (!isAuthenticated || portalChildren.length === 0) {
      setSelectedChildIdState('')
      return
    }
    const stillValid = portalChildren.some((c) => c.id === selectedChildId)
    if (!stillValid) {
      const firstId = portalChildren[0].id
      setSelectedChildIdState(firstId)
      try {
        sessionStorage.setItem(STORAGE_KEY, firstId)
      } catch {
        // Ignore storage errors
      }
    }
  }, [isAuthenticated, portalChildren, selectedChildId])

  const setSelectedChildId = (id) => {
    setSelectedChildIdState(id)
    try {
      if (id) {
        sessionStorage.setItem(STORAGE_KEY, id)
      } else {
        sessionStorage.removeItem(STORAGE_KEY)
      }
    } catch {
      // Ignore storage errors
    }
  }

  const selectedChild =
    portalChildren.find((c) => c.id === selectedChildId) || portalChildren[0] || null

  return (
    <ChildContext.Provider
      value={{
        portalChildren,
        selectedChildId: selectedChild?.id || '',
        selectedChild,
        setSelectedChildId,
        hasMultipleChildren: portalChildren.length > 1,
      }}
    >
      {children}
    </ChildContext.Provider>
  )
}

export function useChild() {
  const ctx = useContext(ChildContext)
  if (!ctx) {
    return {
      portalChildren: [],
      selectedChildId: '',
      selectedChild: null,
      setSelectedChildId: () => {},
      hasMultipleChildren: false,
    }
  }
  return ctx
}
