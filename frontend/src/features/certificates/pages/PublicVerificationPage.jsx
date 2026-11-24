import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { certificatesApi } from '../api/certificatesApi'
import Badge from '../../../components/ui/Badge'

export default function PublicVerificationPage() {
  const { code } = useParams()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!code) return
    const verify = async () => {
      setLoading(true)
      try {
        const res = await certificatesApi.verifyCertificate(code)
        setData(res)
        setError('')
      } catch (err) {
        setError(err.response?.data?.message || 'Certificate verification failed or not found.')
        setData(null)
      } finally {
        setLoading(false)
      }
    }
    verify()
  }, [code])

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col justify-center py-12 sm:px-6 lg:px-8">
      <div className="sm:mx-auto sm:w-full sm:max-w-md text-center mb-6">
        <div className="h-12 w-12 rounded-2xl bg-indigo-600 text-white flex items-center justify-center font-bold text-xl mx-auto mb-3 shadow-md shadow-indigo-600/20">
          ERP
        </div>
        <h2 className="text-2xl font-bold tracking-tight text-slate-900">Official Document Verification</h2>
        <p className="text-xs text-slate-500 mt-1">Institutional Attestation Registry</p>
      </div>

      <div className="sm:mx-auto sm:w-full sm:max-w-lg">
        <div className="bg-white py-8 px-6 shadow-xl border border-slate-200 sm:rounded-2xl sm:px-10">
          {loading ? (
            <div className="py-12 text-center text-xs text-slate-400">Verifying security token...</div>
          ) : error ? (
            <div className="text-center space-y-4">
              <div className="h-14 w-14 rounded-full bg-rose-50 text-rose-600 flex items-center justify-center mx-auto">
                <svg className="w-8 h-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </div>
              <h3 className="text-lg font-bold text-slate-900">Verification Unsuccessful</h3>
              <p className="text-xs text-slate-600 max-w-sm mx-auto">{error}</p>
              <div className="pt-2">
                <span className="font-mono text-xs text-slate-400 bg-slate-100 px-3 py-1 rounded-md">
                  Identifier: {code}
                </span>
              </div>
            </div>
          ) : (
            <div className="space-y-6">
              {/* Verification Status Banner */}
              <div
                className={`p-4 rounded-xl border text-center ${
                  data?.is_valid
                    ? 'bg-emerald-50 border-emerald-200 text-emerald-900'
                    : data?.status === 'EXPIRED'
                    ? 'bg-amber-50 border-amber-200 text-amber-900'
                    : 'bg-rose-50 border-rose-200 text-rose-900'
                }`}
              >
                <div className="font-bold text-base mb-1">
                  {data?.is_valid ? 'Authentic Document Attestation' : `Document Status: ${data?.status}`}
                </div>
                <div className="text-xs opacity-90">{data?.message}</div>
              </div>

              {/* Minimal Non-PII Certificate Data */}
              <div className="divide-y divide-slate-100 border border-slate-200 rounded-xl overflow-hidden text-xs">
                <div className="flex justify-between p-3 bg-slate-50 font-semibold text-slate-700">
                  <span>Certificate Number:</span>
                  <span className="font-mono text-indigo-600">{data?.certificate_number}</span>
                </div>
                <div className="flex justify-between p-3">
                  <span className="text-slate-500">Document Type:</span>
                  <span className="font-semibold text-slate-900">{data?.certificate_type}</span>
                </div>
                <div className="flex justify-between p-3">
                  <span className="text-slate-500">Student Name:</span>
                  <span className="font-semibold text-slate-900">{data?.student_name}</span>
                </div>
                <div className="flex justify-between p-3">
                  <span className="text-slate-500">Admission Identifier:</span>
                  <span className="font-mono text-slate-700">{data?.admission_number}</span>
                </div>
                <div className="flex justify-between p-3">
                  <span className="text-slate-500">Date of Attestation:</span>
                  <span className="text-slate-700">{data?.issue_date}</span>
                </div>
                <div className="flex justify-between p-3">
                  <span className="text-slate-500">Validity Period:</span>
                  <span className="text-slate-700">{data?.valid_until ? `Valid until ${data.valid_until}` : 'Permanent Validity'}</span>
                </div>
                <div className="flex justify-between p-3">
                  <span className="text-slate-500">Issuing Institution:</span>
                  <span className="font-semibold text-slate-900">{data?.school_name}</span>
                </div>
              </div>

              <div className="text-center pt-2 text-[11px] text-slate-400">
                This verification record is cryptographically linked to the official school repository.
              </div>
            </div>
          )}

          <div className="mt-6 pt-4 border-t border-slate-100 text-center">
            <Link
              to="/login"
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-800 transition"
            >
              Sign in to ERP Portal &rarr;
            </Link>
          </div>
        </div>
      </div>
    </div>
  )
}
