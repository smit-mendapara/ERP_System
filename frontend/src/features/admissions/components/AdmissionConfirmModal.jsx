import React, { useState, useEffect } from 'react'
import Modal from '@/components/ui/AppModal'
import { admissionsApi } from '../api/admissionsApi'
import { academicsApi } from '../../academics/api/academicsApi'
import { guardiansApi } from '../../guardians/api/guardiansApi'

import AppSelect from '@/components/ui/AppSelect'
export function AdmissionConfirmModal({
  isOpen,
  onClose,
  application,
  onConfirmed,
}) {
  const [sections, setSections] = useState([])
  const [loadingSections, setLoadingSections] = useState(false)
  const [capacityStatus, setCapacityStatus] = useState(null)

  const [sectionId, setSectionId] = useState('')
  const [familyWorkflow, setFamilyWorkflow] = useState('NEW')
  const [familyLabel, setFamilyLabel] = useState('')

  // Sibling search
  const [siblingSearchQuery, setSiblingSearchQuery] = useState('')
  const [searchingFamilies, setSearchingFamilies] = useState(false)
  const [familySearchResults, setFamilySearchResults] = useState([])
  const [selectedFamily, setSelectedFamily] = useState(null)

  // Capacity override
  const [capacityOverride, setCapacityOverride] = useState(false)
  const [capacityOverrideReason, setCapacityOverrideReason] = useState('')

  const [confirming, setConfirming] = useState(false)
  const [error, setError] = useState(null)
  const [confirmationSuccess, setConfirmationSuccess] = useState(null)
  const [copiedLink, setCopiedLink] = useState(false)

  // 1. Fetch available sections for this application's target class and academic year
  useEffect(() => {
    if (!application || !isOpen) return

    setConfirmationSuccess(null)
    setError(null)
    setSectionId('')
    setFamilyWorkflow('NEW')
    setFamilyLabel(`${application.last_name || 'Student'} Household`)
    setSelectedFamily(null)
    setCapacityOverride(false)
    setCapacityOverrideReason('')

    const loadSectionsAndCapacity = async () => {
      setLoadingSections(true)
      try {
        // Fetch academic classes for this year
        const classes = await academicsApi.getAcademicClasses(application.academic_year)
        // Find academic class that corresponds to application.requested_class
        const matchedClass = classes.find(
          (c) => c.class_grade_id === application.requested_class || c.class_grade?.id === application.requested_class
        )

        if (matchedClass) {
          const secs = await academicsApi.getSections(matchedClass.id)
          setSections(secs || [])
          if (secs && secs.length > 0) {
            setSectionId(secs[0].id)
          }
        } else {
          setSections([])
        }

        // Fetch class capacity status
        const cap = await admissionsApi.getClassCapacities({
          academic_year: application.academic_year,
          class_grade: application.requested_class,
        })
        setCapacityStatus(cap)
      } catch (err) {
        console.error('Failed to load sections or capacity:', err)
      } finally {
        setLoadingSections(false)
      }
    }

    loadSectionsAndCapacity()
  }, [application, isOpen])

  // Sibling family search
  const handleSearchFamilies = async () => {
    if (!siblingSearchQuery.trim()) return
    setSearchingFamilies(true)
    try {
      const results = await guardiansApi.searchFamiliesForAdmission(siblingSearchQuery.trim())
      setFamilySearchResults(results || [])
    } catch (err) {
      console.error('Family search error:', err)
      setFamilySearchResults([])
    } finally {
      setSearchingFamilies(false)
    }
  }

  const handleConfirmAdmission = async (e) => {
    e.preventDefault()
    setError(null)

    if (!sectionId) {
      setError('Please select an active section cohort for enrolment.')
      return
    }

    if (familyWorkflow === 'EXISTING' && !selectedFamily) {
      setError('Please search and select an existing family for sibling admission.')
      return
    }

    if (capacityStatus?.is_full && (!capacityOverride || !capacityOverrideReason.trim())) {
      setError('Class is at full capacity. Please provide a mandatory capacity override reason to proceed.')
      return
    }

    setConfirming(true)
    try {
      const payload = {
        section_id: sectionId,
        family_workflow: familyWorkflow,
        existing_family_id: selectedFamily?.id || null,
        family_label: familyLabel.trim(),
        capacity_override: capacityOverride,
        capacity_override_reason: capacityOverrideReason.trim(),
      }

      const res = await admissionsApi.confirmAdmission(application.id, payload)
      setConfirmationSuccess(res)
      if (onConfirmed) onConfirmed(res)
    } catch (err) {
      console.error('Admission confirmation failed:', err)
      const data = err.response?.data
      if (data && typeof data === 'object') {
        const msg = Object.entries(data)
          .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`)
          .join('\n')
        setError(msg)
      } else {
        setError('Confirmation failed. Please review the inputs and retry.')
      }
    } finally {
      setConfirming(false)
    }
  }

  const handleCopyInviteLink = () => {
    if (!confirmationSuccess?.invitation_token) return
    const fullUrl = `${window.location.origin}/student-invite/${confirmationSuccess.invitation_token}`
    navigator.clipboard.writeText(fullUrl)
    setCopiedLink(true)
    setTimeout(() => setCopiedLink(false), 3000)
  }

  if (confirmationSuccess) {
    return (
      <Modal isOpen={isOpen} onClose={onClose} title="Admission Confirmed Successfully!" maxWidth="max-w-lg">
        <div className="space-y-5 text-center py-2">
          <div className="w-14 h-14 bg-primary/15 text-primary rounded-full flex items-center justify-center mx-auto text-2xl font-bold">
            ✓
          </div>
          <div>
            <h3 className="text-lg font-bold text-foreground">
              {application?.applicant_full_name} is Now Enrolled!
            </h3>
            <p className="text-xs text-muted-foreground mt-1">
              Generated Admission Number:{' '}
              <span className="font-mono font-bold text-primary text-sm">
                {confirmationSuccess.admission_number}
              </span>
            </p>
          </div>

          <div className="bg-muted/50 p-4 rounded-xl border border-border text-left space-y-2 text-xs">
            <div className="font-semibold text-foreground">Student Portal Onboarding Invitation:</div>
            <p className="text-muted-foreground">
              A 24-hour single-use onboarding link has been generated. Provide this link to the student to set their username and password.
            </p>
            <div className="flex items-center gap-2 pt-2">
              <input
                type="text"
                readOnly
                value={`${window.location.origin}/student-invite/${confirmationSuccess.invitation_token}`}
                className="w-full px-2.5 py-1.5 text-xs bg-background border border-border rounded font-mono text-foreground"
              />
              <button
                type="button"
                onClick={handleCopyInviteLink}
                className="px-3 py-1.5 text-xs font-semibold bg-primary text-white rounded hover:bg-primary/90 whitespace-nowrap cursor-pointer shadow-xs"
              >
                {copiedLink ? 'Copied!' : 'Copy Link'}
              </button>
            </div>
          </div>

          <div className="pt-3">
            <button
              type="button"
              onClick={onClose}
              className="w-full py-2 bg-slate-900 text-white text-sm font-semibold rounded-lg hover:bg-slate-800 transition cursor-pointer"
            >
              Done & Return
            </button>
          </div>
        </div>
      </Modal>
    )
  }

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={`Confirm Admission: ${application?.applicant_full_name || ''}`}
      maxWidth="max-w-2xl"
    >
      <form onSubmit={handleConfirmAdmission} className="space-y-5">
        {error && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-lg whitespace-pre-line">
            {error}
          </div>
        )}

        {/* Section 1: Target Placement Summary & Section Selection */}
        <div className="bg-muted/50 p-4 rounded-xl border border-border space-y-3">
          <div className="flex flex-wrap items-center justify-between text-xs">
            <div>
              <span className="text-muted-foreground">Academic Year:</span>{' '}
              <strong className="text-foreground">{application?.academic_year_name}</strong>
            </div>
            <div>
              <span className="text-muted-foreground">Requested Class:</span>{' '}
              <strong className="text-foreground">{application?.requested_class_name}</strong>
            </div>
          </div>

          {/* Capacity Indicator */}
          {capacityStatus && (
            <div
              className={`p-2.5 rounded-lg border text-xs flex items-center justify-between ${
                capacityStatus.is_full
                  ? 'bg-amber-50 border-amber-200 text-amber-900'
                  : 'bg-primary/10 border-primary/30 text-primary'
              }`}
            >
              <span>
                Capacity Status: <strong>{capacityStatus.current_enrolments} / {capacityStatus.max_capacity}</strong>{' '}
                enrolled ({capacityStatus.available_seats} seats available)
              </span>
              <span className="font-semibold uppercase tracking-wider text-[10px]">
                {capacityStatus.is_full ? 'Capacity Full' : 'Seats Available'}
              </span>
            </div>
          )}

          {/* Section Selection */}
          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">
              Assign Section Cohort *
            </label>
            {loadingSections ? (
              <div className="text-xs text-muted-foreground">Loading sections...</div>
            ) : sections.length === 0 ? (
              <div className="text-xs text-rose-600 font-medium">
                No sections found for this class in {application?.academic_year_name}. Please configure sections in Academic Management first.
              </div>
            ) : (
              <AppSelect
                required
                value={sectionId}
                onChange={(e) => setSectionId(e.target.value)}
                className="w-full px-3 py-2 text-sm bg-background border border-border rounded-lg focus:ring-2 focus:ring-ring focus:outline-hidden"
              >
                {sections.map((s) => (
                  <option key={s.id} value={s.id}>
                    Section {s.name}
                  </option>
                ))}
              </AppSelect>
            )}
          </div>
        </div>

        {/* Section 2: Family & Sibling Association */}
        <div className="space-y-3">
          <h4 className="text-xs font-bold text-foreground uppercase tracking-wider">
            Family & Guardian Association
          </h4>

          <div className="grid grid-cols-2 gap-3">
            <button
              type="button"
              onClick={() => setFamilyWorkflow('NEW')}
              className={`p-3 text-left rounded-lg border transition cursor-pointer text-xs ${
                familyWorkflow === 'NEW'
                  ? 'border-primary bg-primary/10/50 text-primary font-semibold'
                  : 'border-border bg-background text-foreground hover:bg-muted/50'
              }`}
            >
              <div className="font-bold">Create New Family</div>
              <div className="text-[11px] text-muted-foreground mt-0.5">
                New household with {application?.primary_guardian_name} as primary guardian.
              </div>
            </button>

            <button
              type="button"
              onClick={() => setFamilyWorkflow('EXISTING')}
              className={`p-3 text-left rounded-lg border transition cursor-pointer text-xs ${
                familyWorkflow === 'EXISTING'
                  ? 'border-primary bg-primary/10/50 text-primary font-semibold'
                  : 'border-border bg-background text-foreground hover:bg-muted/50'
              }`}
            >
              <div className="font-bold">Existing Family (Sibling)</div>
              <div className="text-[11px] text-muted-foreground mt-0.5">
                Link this applicant to an existing family unit with enrolled siblings.
              </div>
            </button>
          </div>

          {familyWorkflow === 'NEW' ? (
            <div>
              <label className="block text-xs font-semibold text-foreground mb-1">
                Family Household Label
              </label>
              <input
                type="text"
                value={familyLabel}
                onChange={(e) => setFamilyLabel(e.target.value)}
                placeholder="e.g. Kapoor Household"
                className="w-full px-3 py-1.5 text-sm border border-border rounded-lg focus:ring-2 focus:ring-ring focus:outline-hidden"
              />
            </div>
          ) : (
            <div className="bg-muted/50 p-3 rounded-lg border border-border space-y-2">
              <label className="block text-xs font-semibold text-foreground">
                Search Sibling's Family
              </label>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={siblingSearchQuery}
                  onChange={(e) => setSiblingSearchQuery(e.target.value)}
                  placeholder="Guardian name, phone, or family label..."
                  className="w-full px-3 py-1.5 text-xs bg-background border border-border rounded-lg"
                />
                <button
                  type="button"
                  onClick={handleSearchFamilies}
                  disabled={searchingFamilies}
                  className="px-3 py-1.5 text-xs bg-primary text-white rounded-lg font-medium hover:bg-primary/90 cursor-pointer disabled:opacity-50"
                >
                  {searchingFamilies ? 'Searching...' : 'Search'}
                </button>
              </div>

              {familySearchResults.length > 0 && (
                <div className="max-h-36 overflow-y-auto divide-y divide-slate-200 border border-border rounded-lg bg-background mt-2">
                  {familySearchResults.map((fam) => (
                    <div
                      key={fam.id}
                      onClick={() => setSelectedFamily(fam)}
                      className={`p-2 text-xs cursor-pointer flex items-center justify-between ${
                        selectedFamily?.id === fam.id ? 'bg-primary/10 font-semibold text-primary' : 'hover:bg-muted/50'
                      }`}
                    >
                      <div>
                        <div>{fam.display_name || fam.family_label}</div>
                        <div className="text-[11px] text-muted-foreground">
                          Primary: {fam.primary_guardian?.full_name} ({fam.primary_guardian?.mobile_number})
                        </div>
                      </div>
                      {selectedFamily?.id === fam.id && (
                        <span className="text-primary font-bold">Selected</span>
                      )}
                    </div>
                  ))}
                </div>
              )}

              {selectedFamily && (
                <div className="p-2 bg-primary/10 text-primary text-xs rounded border border-primary/30">
                  Selected Family: <strong>{selectedFamily.display_name || selectedFamily.family_label}</strong>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Section 3: Capacity Override (if full) */}
        {capacityStatus?.is_full && (
          <div className="p-3 bg-amber-50 rounded-xl border border-amber-300 space-y-2">
            <div className="flex items-start gap-2">
              <input
                type="checkbox"
                id="capacity_override"
                checked={capacityOverride}
                onChange={(e) => setCapacityOverride(e.target.checked)}
                className="mt-1 h-4 w-4 text-primary rounded border-border"
              />
              <label htmlFor="capacity_override" className="text-xs font-semibold text-amber-900 cursor-pointer">
                Authorize Class Capacity Override
              </label>
            </div>
            {capacityOverride && (
              <div>
                <label className="block text-xs font-medium text-amber-900 mb-1">
                  Mandatory Override Reason *
                </label>
                <textarea
                  rows={2}
                  required
                  value={capacityOverrideReason}
                  onChange={(e) => setCapacityOverrideReason(e.target.value)}
                  placeholder="Specify official reason / principal sanction for exceeding sanctioned class capacity..."
                  className="w-full px-3 py-1.5 text-xs bg-background border border-amber-300 rounded-lg text-foreground focus:outline-hidden"
                />
              </div>
            )}
          </div>
        )}

        {/* Buttons */}
        <div className="flex justify-end gap-3 pt-3 border-t border-border">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-sm font-medium border border-border bg-background text-foreground rounded-lg hover:bg-muted/50 transition cursor-pointer"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={confirming || !sectionId || sections.length === 0}
            className="px-4 py-2 text-sm font-medium bg-primary text-white rounded-lg hover:bg-emerald-700 transition cursor-pointer shadow-xs disabled:opacity-50"
          >
            {confirming ? 'Enrolling Student...' : 'Confirm Admission & Enrol'}
          </button>
        </div>
      </form>
    </Modal>
  )
}

export default AdmissionConfirmModal
