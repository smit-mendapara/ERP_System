import React, { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { admissionsApi } from '../api/admissionsApi'

export function StudentInviteAcceptPage() {
  const { token } = useParams()

  const [loading, setLoading] = useState(true)
  const [tokenInfo, setTokenInfo] = useState(null)
  const [tokenError, setTokenError] = useState(null)

  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')

  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState(null)
  const [success, setSuccess] = useState(false)

  useEffect(() => {
    const validateToken = async () => {
      setLoading(true)
      try {
        const data = await admissionsApi.validateStudentInviteToken(token)
        setTokenInfo(data)
      } catch (err) {
        console.error('Invalid token:', err)
        setTokenError(
          err.response?.data?.message || 'This student invitation link is invalid or has expired.'
        )
      } finally {
        setLoading(false)
      }
    }

    if (token) {
      validateToken()
    }
  }, [token])

  const handleSubmit = async (e) => {
    e.preventDefault()
    setFormError(null)

    if (password.length < 8) {
      setFormError('Password must be at least 8 characters long.')
      return
    }

    if (password !== confirmPassword) {
      setFormError('Passwords do not match.')
      return
    }

    setSubmitting(true)
    try {
      await admissionsApi.acceptStudentInvite({
        token,
        username: username.trim(),
        password,
      })
      setSuccess(true)
    } catch (err) {
      console.error('Registration failed:', err)
      const data = err.response?.data
      if (data && typeof data === 'object') {
        const msg = Object.entries(data)
          .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`)
          .join('\n')
        setFormError(msg)
      } else {
        setFormError('Failed to create account. Please check your credentials.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-muted/50 flex items-center justify-center p-4">
        <div className="text-center text-sm text-muted-foreground">Validating student invitation...</div>
      </div>
    )
  }

  if (tokenError) {
    return (
      <div className="min-h-screen bg-muted/50 flex items-center justify-center p-4">
        <div className="bg-background p-8 rounded-2xl border border-border shadow-sm max-w-md w-full text-center space-y-4">
          <div className="w-12 h-12 rounded-full bg-rose-100 text-rose-600 flex items-center justify-center mx-auto text-xl font-bold">
            ✕
          </div>
          <h2 className="text-lg font-bold text-foreground">Invitation Link Invalid</h2>
          <p className="text-xs text-muted-foreground leading-relaxed">{tokenError}</p>
          <div className="pt-2">
            <Link
              to="/login"
              className="inline-block px-4 py-2 text-xs font-semibold bg-slate-900 text-white rounded-lg hover:bg-slate-800"
            >
              Return to Login
            </Link>
          </div>
        </div>
      </div>
    )
  }

  if (success) {
    return (
      <div className="min-h-screen bg-muted/50 flex items-center justify-center p-4">
        <div className="bg-background p-8 rounded-2xl border border-border shadow-sm max-w-md w-full text-center space-y-4">
          <div className="w-12 h-12 rounded-full bg-primary/15 text-primary flex items-center justify-center mx-auto text-xl font-bold">
            ✓
          </div>
          <h2 className="text-lg font-bold text-foreground">Welcome to School ERP!</h2>
          <p className="text-xs text-muted-foreground leading-relaxed">
            Your student portal login credentials have been created successfully. You can now access your timetable, attendance, and student dossier.
          </p>
          <div className="pt-2">
            <Link
              to="/login"
              className="inline-block px-5 py-2.5 text-xs font-bold bg-primary text-white rounded-lg hover:bg-primary/90 shadow-xs"
            >
              Proceed to Sign In
            </Link>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-muted/50 flex items-center justify-center p-4">
      <div className="bg-background p-8 rounded-2xl border border-border shadow-sm max-w-md w-full space-y-6">
        <div>
          <div className="text-xs uppercase font-bold text-primary tracking-wider mb-1">
            Student Portal Onboarding
          </div>
          <h2 className="text-xl font-bold text-foreground">
            Welcome, {tokenInfo?.student_name}
          </h2>
          <p className="text-xs text-muted-foreground mt-0.5">
            Admission Number: <span className="font-mono font-bold text-primary">{tokenInfo?.admission_number}</span>
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 text-xs">
          {formError && (
            <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-lg whitespace-pre-line">
              {formError}
            </div>
          )}

          <div>
            <label className="block font-semibold text-foreground mb-1">Choose Username *</label>
            <input
              type="text"
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="e.g. ishan.bose"
              className="w-full px-3 py-2 text-sm border border-border rounded-lg focus:ring-2 focus:ring-ring focus:outline-hidden"
            />
          </div>

          <div>
            <label className="block font-semibold text-foreground mb-1">Choose Password *</label>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="At least 8 characters"
              className="w-full px-3 py-2 text-sm border border-border rounded-lg focus:ring-2 focus:ring-ring focus:outline-hidden"
            />
          </div>

          <div>
            <label className="block font-semibold text-foreground mb-1">Confirm Password *</label>
            <input
              type="password"
              required
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Re-enter password"
              className="w-full px-3 py-2 text-sm border border-border rounded-lg focus:ring-2 focus:ring-ring focus:outline-hidden"
            />
          </div>

          <div className="pt-2">
            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 text-sm font-bold bg-primary text-white rounded-lg hover:bg-primary/90 transition cursor-pointer shadow-xs disabled:opacity-50"
            >
              {submitting ? 'Creating Account...' : 'Complete Registration'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

export default StudentInviteAcceptPage
