import React, { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { guardiansApi } from '../api/guardiansApi'

export function GuardianInviteAcceptPage() {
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
        const data = await guardiansApi.validateGuardianInviteToken(token)
        setTokenInfo(data)
      } catch (err) {
        setTokenError(
          err.response?.data?.message || 'This guardian invitation link is invalid or has expired.'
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
      await guardiansApi.acceptGuardianInvite({
        token,
        username: username.trim(),
        password,
      })
      setSuccess(true)
    } catch (err) {
      const data = err.response?.data
      if (data && typeof data === 'object') {
        const msg = Object.entries(data)
          .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`)
          .join('\n')
        setFormError(msg)
      } else {
        setFormError('Failed to create guardian account. Please check your credentials.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-muted/50 flex items-center justify-center p-4">
        <div className="text-center text-sm text-muted-foreground">Validating guardian invitation...</div>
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
          <h2 className="text-lg font-bold text-foreground">Parent Portal Account Ready!</h2>
          <p className="text-xs text-muted-foreground">
            Your guardian account <strong className="font-mono text-foreground">{username}</strong> has been created.
            You can now sign in to access your family &amp; children&apos;s portal.
          </p>
          <div className="pt-2">
            <Link
              to="/login"
              className="inline-block w-full py-2.5 text-xs font-semibold bg-primary text-white rounded-lg hover:bg-primary/90 shadow-xs"
            >
              Proceed to Login
            </Link>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-muted/50 flex items-center justify-center p-4">
      <div className="bg-background p-6 sm:p-8 rounded-2xl border border-border shadow-sm max-w-md w-full space-y-5">
        <div className="text-center space-y-1">
          <div className="h-10 w-10 rounded-xl bg-primary text-white flex items-center justify-center font-bold mx-auto mb-2">
            ERP
          </div>
          <h1 className="text-xl font-bold text-foreground">Parent / Guardian Portal Setup</h1>
          <p className="text-xs text-muted-foreground">
            Create your single family login to access all linked children&apos;s records.
          </p>
        </div>

        <div className="bg-muted/50 rounded-xl p-3.5 border border-border text-xs space-y-1.5">
          <div className="flex justify-between">
            <span className="text-muted-foreground">Guardian:</span>
            <span className="font-semibold text-foreground">{tokenInfo?.guardian_name}</span>
          </div>
          {tokenInfo?.mobile_number && (
            <div className="flex justify-between">
              <span className="text-muted-foreground">Mobile:</span>
              <span className="font-mono text-foreground">{tokenInfo.mobile_number}</span>
            </div>
          )}
          {tokenInfo?.children?.length > 0 && (
            <div className="pt-1 border-t border-border">
              <span className="text-muted-foreground block mb-1">Linked Student(s):</span>
              <div className="flex flex-wrap gap-1">
                {tokenInfo.children.map((c) => (
                  <span
                    key={c.id}
                    className="px-2 py-0.5 rounded bg-primary/10 text-primary border border-primary/30 font-medium"
                  >
                    {c.full_name} ({c.admission_number})
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>

        {formError && (
          <div className="p-3 bg-rose-50 border border-rose-200 rounded-lg text-xs text-rose-700 whitespace-pre-line">
            {formError}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3.5">
          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">
              Choose Username *
            </label>
            <input
              type="text"
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="e.g. sharma.family"
              className="w-full px-3 py-2 text-sm border border-border rounded-lg focus:outline-hidden focus:ring-2 focus:ring-ring"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">
              Password (min 8 chars) *
            </label>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-border rounded-lg focus:outline-hidden focus:ring-2 focus:ring-ring"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">
              Confirm Password *
            </label>
            <input
              type="password"
              required
              minLength={8}
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-border rounded-lg focus:outline-hidden focus:ring-2 focus:ring-ring"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-2.5 text-sm font-semibold bg-primary text-white rounded-xl hover:bg-primary/90 shadow-xs transition disabled:opacity-50"
          >
            {submitting ? 'Creating Account...' : 'Activate Guardian Account'}
          </button>
        </form>
      </div>
    </div>
  )
}

export default GuardianInviteAcceptPage
