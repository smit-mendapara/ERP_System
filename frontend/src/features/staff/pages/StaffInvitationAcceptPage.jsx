import { useState, useEffect } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import staffApi from '../api/staffApi'
import Button from '@/components/ui/AppButton'
import Input from '@/components/ui/AppInput'
import Alert from '@/components/ui/AppAlert'

export default function StaffInvitationAcceptPage() {
  const { token } = useParams()
  const navigate = useNavigate()

  const [loading, setLoading] = useState(true)
  const [tokenInfo, setTokenInfo] = useState(null)
  const [validationError, setValidationError] = useState('')

  // Form State
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [success, setSuccess] = useState(false)

  useEffect(() => {
    let isMounted = true
    if (!token) {
      setValidationError('No invitation token provided.')
      setLoading(false)
      return
    }

    staffApi.validateInvitationToken(token)
      .then((data) => {
        if (isMounted) {
          setTokenInfo(data)
          if (data.staff_name) {
            const clean = data.staff_name.toLowerCase().replace(/[^a-z0-9]/g, '_')
            setUsername(clean)
          }
        }
      })
      .catch((err) => {
        if (isMounted) {
          setValidationError(err.response?.data?.detail || 'Invalid or expired invitation link.')
        }
      })
      .finally(() => {
        if (isMounted) {
          setLoading(false)
        }
      })

    return () => {
      isMounted = false
    }
  }, [token])

  const handleSubmit = async (e) => {
    e.preventDefault()
    setFormError('')

    if (password !== confirmPassword) {
      setFormError('Passwords do not match.')
      return
    }

    if (password.length < 8) {
      setFormError('Password must be at least 8 characters long.')
      return
    }

    setSubmitting(true)
    try {
      await staffApi.acceptInvitation({
        token,
        username,
        password,
        confirm_password: confirmPassword,
      })
      setSuccess(true)
    } catch (err) {
      const detail = err.response?.data
      if (detail && typeof detail === 'object') {
        const errors = Object.entries(detail)
          .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(' ') : v}`)
          .join(' | ')
        setFormError(errors)
      } else {
        setFormError(err.message || 'Failed to complete registration.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-muted/50 flex flex-col justify-center py-12 sm:px-6 lg:px-8">
      <div className="sm:mx-auto sm:w-full sm:max-w-md">
        <div className="text-center space-y-2">
          <div className="w-12 h-12 bg-primary rounded-xl mx-auto flex items-center justify-center text-white font-bold text-xl shadow-md">
            ERP
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-foreground">
            Staff Portal Registration
          </h2>
          <p className="text-xs text-muted-foreground">
            Set up your credentials to access the institution portal.
          </p>
        </div>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
        <div className="bg-background py-8 px-6 shadow-sm rounded-2xl border border-border sm:px-10">
          {loading ? (
            <div className="text-center py-10 space-y-3">
              <div className="w-8 h-8 border-3 border-primary border-t-transparent rounded-full animate-spin mx-auto" />
              <p className="text-xs text-muted-foreground font-medium">Validating invitation link...</p>
            </div>
          ) : validationError ? (
            <div className="text-center space-y-4 py-4">
              <div className="w-12 h-12 bg-red-100 text-destructive rounded-full flex items-center justify-center mx-auto font-bold text-xl">
                ✕
              </div>
              <h3 className="text-lg font-bold text-foreground">Invalid or Expired Link</h3>
              <p className="text-xs text-muted-foreground leading-relaxed">
                {validationError}
              </p>
              <div className="bg-muted/50 p-3 rounded-lg border border-border text-xs text-muted-foreground text-left space-y-1">
                <p className="font-semibold text-foreground">Need access?</p>
                <p>
                  Invitation links expire after 24 hours and can only be used once. Please contact your School Administrator to issue a fresh invitation link.
                </p>
              </div>
              <div className="pt-2">
                <Link to="/login">
                  <Button variant="outline" size="sm" className="w-full">
                    Return to Login
                  </Button>
                </Link>
              </div>
            </div>
          ) : success ? (
            <div className="text-center space-y-4 py-4">
              <div className="w-14 h-14 bg-primary/15 text-primary rounded-full flex items-center justify-center mx-auto font-bold text-2xl">
                ✓
              </div>
              <h3 className="text-xl font-bold text-foreground">Account Setup Complete!</h3>
              <p className="text-xs text-muted-foreground leading-relaxed">
                Your staff portal login account has been created successfully with the username{' '}
                <strong className="font-mono text-foreground bg-muted px-1 py-0.5 rounded">{username}</strong>.
              </p>
              <div className="pt-4">
                <Button onClick={() => navigate('/login')} className="w-full">
                  Proceed to Login
                </Button>
              </div>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="bg-primary/10 border border-primary/30 rounded-xl p-3 text-xs text-primary space-y-1">
                <p className="font-semibold text-indigo-950">Welcome, {tokenInfo.staff_name}!</p>
                <p className="text-muted-foreground">
                  Category: <strong>{tokenInfo.category_name}</strong>
                  {tokenInfo.designation_name && ` • ${tokenInfo.designation_name}`}
                  {tokenInfo.department_name && ` • ${tokenInfo.department_name}`}
                </p>
              </div>

              {formError && <Alert variant="danger">{formError}</Alert>}

              <Input
                label="Choose Username"
                value={username}
                onChange={(e) => setUsername(e.target.value.toLowerCase().trim())}
                placeholder="e.g. john_doe"
                required
              />

              <Input
                label="Create Password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Minimum 8 characters"
                required
              />

              <Input
                label="Confirm Password"
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Re-enter password"
                required
              />

              <div className="text-[11px] text-muted-foreground">
                Password must be at least 8 characters and not too common.
              </div>

              <div className="pt-2">
                <Button type="submit" disabled={submitting} className="w-full">
                  {submitting ? 'Creating Account...' : 'Complete Registration'}
                </Button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  )
}
