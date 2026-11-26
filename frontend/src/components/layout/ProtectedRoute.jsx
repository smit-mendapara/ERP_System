import React from 'react'
import { Navigate, useLocation, Outlet, Link } from 'react-router-dom'
import { useAuth } from '../../features/auth/context/AuthContext'

export function ProtectedRoute({ allowedRoles = null, children = null }) {
  const { isAuthenticated, isLoading, roles } = useAuth()
  const location = useLocation()

  if (isLoading) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center bg-muted/50 text-muted-foreground">
        <div className="h-10 w-10 border-4 border-primary/30 border-t-indigo-600 rounded-full animate-spin"></div>
        <p className="mt-4 text-sm font-medium">Verifying session...</p>
      </div>
    )
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  // If specific roles are required, verify that current user has at least one of them
  if (allowedRoles && allowedRoles.length > 0) {
    const hasRequiredRole = roles.some((role) => allowedRoles.includes(role))
    if (!hasRequiredRole) {
      return (
        <div className="min-h-[60vh] flex flex-col items-center justify-center px-4 text-center">
          <div className="h-16 w-16 bg-amber-50 text-amber-600 rounded-2xl flex items-center justify-center mb-4 border border-amber-200">
            <svg className="w-8 h-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          </div>
          <h2 className="text-xl font-bold text-foreground">Access Restricted</h2>
          <p className="mt-2 text-sm text-muted-foreground max-w-md">
            Your account does not possess the necessary role permissions to access this module.
          </p>
          <div className="mt-6">
            <Link
              to="/"
              className="px-4 py-2 text-sm font-semibold text-white bg-primary rounded-lg hover:bg-primary/90 transition"
            >
              Return to Overview
            </Link>
          </div>
        </div>
      )
    }
  }

  return children ? children : <Outlet />
}

export default ProtectedRoute

