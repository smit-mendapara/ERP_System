import React, { useState, useEffect, useMemo } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { promotionsApi } from '../api/promotionsApi'
import PromotionPreviewModal from '../components/PromotionPreviewModal'
import ChangeDecisionModal from '../components/ChangeDecisionModal'

import AppSelect from '@/components/ui/AppSelect'
export default function PromotionProcessingPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const transitionId = searchParams.get('transition')
  const initialClassId = searchParams.get('class') || ''

  // State
  const [allTransitions, setAllTransitions] = useState([])
  const [transition, setTransition] = useState(null)
  const [sourceClasses, setSourceClasses] = useState([])
  const [destinationClasses, setDestinationClasses] = useState([])
  const [sectionsByClass, setSectionsByClass] = useState({})
  const [decisions, setDecisions] = useState([])

  // Filters
  const [selectedAcademicYearId, setSelectedAcademicYearId] = useState('')
  const [selectedClassId, setSelectedClassId] = useState(initialClassId)
  const [selectedSectionId, setSelectedSectionId] = useState('')
  const [filterDecision, setFilterDecision] = useState('')
  const [searchQuery, setSearchQuery] = useState('')
  const [filterFinalized, setFilterFinalized] = useState('')

  // Pagination
  const [currentPage, setCurrentPage] = useState(1)
  const [pageSize, setPageSize] = useState(25)

  // Loading & alerts
  const [isLoading, setIsLoading] = useState(true)
  const [isSavingDrafts, setIsSavingDrafts] = useState(false)
  const [isConfirming, setIsConfirming] = useState(false)
  const [error, setError] = useState(null)
  const [successMsg, setSuccessMsg] = useState(null)
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false)

  // Selection for bulk actions
  const [selectedIds, setSelectedIds] = useState(new Set())
  const [bulkDecision, setBulkDecision] = useState('PROMOTED')
  const [bulkClassId, setBulkClassId] = useState('')
  const [bulkSectionId, setBulkSectionId] = useState('')
  const [bulkReason, setBulkReason] = useState('')

  // Modals
  const [isPreviewOpen, setIsPreviewOpen] = useState(false)
  const [previewSummary, setPreviewSummary] = useState(null)
  const [changeDecisionRecord, setChangeDecisionRecord] = useState(null)

  // 1. Initial Load: Load transitions list and resolve active transition ID
  useEffect(() => {
    loadTransitionsAndMetadata()
  }, [transitionId])

  const loadTransitionsAndMetadata = async () => {
    setIsLoading(true)
    setError(null)
    try {
      const transList = await promotionsApi.getTransitions()
      setAllTransitions(transList)

      let activeId = transitionId
      if (!activeId) {
        // If not in URL, pick in-progress transition or first transition
        const defaultTrans = transList.find((t) => t.status === 'IN_PROGRESS') || transList[0]
        if (defaultTrans) {
          activeId = defaultTrans.id
          setSearchParams(
            (prev) => {
              prev.set('transition', defaultTrans.id)
              return prev
            },
            { replace: true }
          )
        }
      }

      if (!activeId) {
        setIsLoading(false)
        return
      }

      // Fetch the transition details
      const trans = await promotionsApi.getTransition(activeId)
      setTransition(trans)
      setSelectedAcademicYearId(trans.source_academic_year)

      // Fetch classes for both source and destination academic years
      const [srcClasses, destClasses] = await Promise.all([
        promotionsApi.getAcademicClasses(trans.source_academic_year),
        promotionsApi.getAcademicClasses(trans.destination_academic_year),
      ])
      setSourceClasses(srcClasses)
      setDestinationClasses(destClasses)

      // Pre-load sections for destination classes (using embedded sections or fallback fetching)
      const secMap = {}
      destClasses.forEach((dc) => {
        secMap[dc.id] = dc.sections || []
      })
      await Promise.all(
        destClasses.map(async (dc) => {
          if (!secMap[dc.id] || secMap[dc.id].length === 0) {
            try {
              const secs = await promotionsApi.getSections(dc.id)
              secMap[dc.id] = secs
            } catch (e) {
              secMap[dc.id] = []
            }
          }
        })
      )
      setSectionsByClass(secMap)

      // Auto-set default bulk class if available
      if (destClasses.length > 0 && !bulkClassId) {
        setBulkClassId(destClasses[0].id)
        const initialSecs = secMap[destClasses[0].id] || destClasses[0].sections || []
        if (initialSecs.length > 0) {
          setBulkSectionId(initialSecs[0].id)
        }
      }
    } catch (err) {
      console.error(err)
      setError('Failed to load promotion transition details.')
    } finally {
      setIsLoading(false)
    }
  }

  // Derived academic years from transitions
  const academicYears = useMemo(() => {
    const map = new Map()
    allTransitions.forEach((t) => {
      if (t.source_academic_year && !map.has(t.source_academic_year)) {
        map.set(t.source_academic_year, {
          id: t.source_academic_year,
          name: t.source_academic_year_name,
          transitionId: t.id,
        })
      }
    })
    return Array.from(map.values())
  }, [allTransitions])

  // Dynamically populated sections for selected source class
  const sourceSections = useMemo(() => {
    if (!selectedClassId) return []
    const sc = sourceClasses.find((c) => c.id === selectedClassId)
    return sc?.sections || []
  }, [selectedClassId, sourceClasses])

  // Filter change handlers ensuring previous selections are cleared
  const handleAcademicYearChange = (yearId) => {
    setSelectedAcademicYearId(yearId)
    setSelectedClassId('')
    setSelectedSectionId('')
    setSelectedIds(new Set())
    setCurrentPage(1)
    const matchingTrans = allTransitions.find((t) => t.source_academic_year === yearId)
    if (matchingTrans) {
      setSearchParams({ transition: matchingTrans.id })
    }
  }

  const handleClassChange = (classId) => {
    setSelectedClassId(classId)
    setSelectedSectionId('')
    setSelectedIds(new Set())
    setCurrentPage(1)
    setSearchParams((prev) => {
      if (classId) prev.set('class', classId)
      else prev.delete('class')
      return prev
    })
  }

  const handleSectionChange = (sectionId) => {
    setSelectedSectionId(sectionId)
    setSelectedIds(new Set())
    setCurrentPage(1)
  }

  // 2. Load Decisions whenever filters change or when refreshed
  useEffect(() => {
    const activeId = transitionId || transition?.id
    if (activeId) {
      loadDecisions(activeId)
    }
  }, [transitionId, transition?.id, selectedAcademicYearId, selectedClassId, selectedSectionId, filterDecision, filterFinalized])

  const loadDecisions = async (activeId = transitionId || transition?.id) => {
    if (!activeId) return
    setIsLoading(true)
    setError(null)
    try {
      const params = {
        all: 'true',
        academic_year: selectedAcademicYearId || transition?.source_academic_year || undefined,
        academic_class: selectedClassId || undefined,
        section: selectedSectionId || undefined,
        decision: filterDecision || undefined,
        is_finalized: filterFinalized !== '' ? filterFinalized : undefined,
      }
      const data = await promotionsApi.getDecisions(activeId, params)
      const list = data.results || data
      setDecisions(list)
      setSelectedIds(new Set())
      setHasUnsavedChanges(false)
      setCurrentPage(1)
    } catch (err) {
      console.error(err)
      setError('Failed to load student promotion decisions.')
    } finally {
      setIsLoading(false)
    }
  }

  // Filtered decisions in UI (search query)
  const filteredDecisions = useMemo(() => {
    if (!searchQuery.trim()) return decisions
    const q = searchQuery.toLowerCase().trim()
    return decisions.filter(
      (d) =>
        d.student_name?.toLowerCase().includes(q) ||
        d.admission_number?.toLowerCase().includes(q) ||
        d.source_section_name?.toLowerCase().includes(q)
    )
  }, [decisions, searchQuery])

  // Pagination calculations
  const totalPages = useMemo(() => {
    if (pageSize === 'all' || filteredDecisions.length === 0) return 1
    return Math.ceil(filteredDecisions.length / pageSize)
  }, [filteredDecisions.length, pageSize])

  const paginatedDecisions = useMemo(() => {
    if (pageSize === 'all') return filteredDecisions
    const start = (currentPage - 1) * pageSize
    return filteredDecisions.slice(start, start + pageSize)
  }, [filteredDecisions, currentPage, pageSize])

  // Eligible matching decisions (unfinalized) across all pages
  const eligibleMatchingDecisions = useMemo(() => {
    return filteredDecisions.filter((d) => !d.is_finalized)
  }, [filteredDecisions])

  const eligibleCount = eligibleMatchingDecisions.length
  const selectedEligibleCount = useMemo(() => {
    return eligibleMatchingDecisions.filter((d) => selectedIds.has(d.id)).length
  }, [eligibleMatchingDecisions, selectedIds])

  const isAllSelected = eligibleCount > 0 && selectedEligibleCount === eligibleCount
  const isIndeterminate = selectedEligibleCount > 0 && !isAllSelected

  const handleSelectAll = (e) => {
    if (e.target.checked) {
      // Selects all eligible students across ALL pages
      const allIds = new Set(eligibleMatchingDecisions.map((d) => d.id))
      setSelectedIds(allIds)
    } else {
      setSelectedIds(new Set())
    }
  }

  const handleSelectAllSection = () => {
    const allIds = new Set(eligibleMatchingDecisions.map((d) => d.id))
    setSelectedIds(allIds)
  }

  const handleClearSelection = () => {
    setSelectedIds(new Set())
  }

  // Handle local cell edit in drafts
  const handleCellChange = (id, field, value) => {
    setDecisions((prev) =>
      prev.map((item) => {
        if (item.id !== id) return item
        const updated = { ...item, [field]: value }

        // If decision changed to Transferred or Withdrawn, clear destination class/section
        if (field === 'decision') {
          if (value === 'TRANSFERRED_OUT' || value === 'WITHDRAWN' || value === 'GRADUATED') {
            updated.destination_class = null
            updated.destination_section = null
            updated.destination_class_name = ''
            updated.destination_section_name = ''
          } else if (value === 'PROMOTED' || value === 'RETAINED') {
            // Auto-select destination class if empty or re-evaluating
            if (destinationClasses.length > 0) {
              const currentGradeName = item.source_class_name
              let targetGrade
              if (value === 'RETAINED') {
                targetGrade = destinationClasses.find(
                  (dc) => (dc.class_grade_name || dc.name) === currentGradeName
                ) || destinationClasses[0]
              } else {
                // For PROMOTED: find the next grade in display order progression
                const currentSrcClass = sourceClasses.find(
                  (sc) => sc.id === item.source_class_id || (sc.class_grade_name || sc.name) === currentGradeName
                )
                const currentOrder = currentSrcClass?.class_grade_display_order ?? -1
                targetGrade = destinationClasses.find(
                  (dc) => (dc.class_grade_display_order ?? 0) > currentOrder
                ) || destinationClasses.find(
                  (dc) => (dc.class_grade_name || dc.name) === currentGradeName
                ) || destinationClasses[0]
              }

              if (targetGrade) {
                updated.destination_class = targetGrade.id
                updated.destination_class_name = targetGrade.class_grade_name || targetGrade.name
                const secs = sectionsByClass[targetGrade.id] || targetGrade.sections || []
                if (secs.length > 0) {
                  const matchingSec = secs.find((s) => s.name === item.source_section_name) || secs[0]
                  updated.destination_section = matchingSec.id
                  updated.destination_section_name = matchingSec.name
                }
              }
            }
          }
        }

        // If destination class changed manually, update section options
        if (field === 'destination_class') {
          const destCls = destinationClasses.find((dc) => dc.id === value)
          updated.destination_class_name = destCls ? (destCls.class_grade_name || destCls.name) : ''
          const secs = sectionsByClass[value] || destCls?.sections || []
          const matchingSec = secs.find((s) => s.id === updated.destination_section) || secs[0]
          updated.destination_section = matchingSec?.id || null
          updated.destination_section_name = matchingSec?.name || ''
        }

        // If destination section changed manually
        if (field === 'destination_section') {
          const secs = sectionsByClass[updated.destination_class] || []
          const secObj = secs.find((s) => s.id === value)
          updated.destination_section_name = secObj ? secObj.name : ''
        }

        return updated
      })
    )
    setHasUnsavedChanges(true)
  }

  // Save drafts
  const handleSaveDrafts = async () => {
    const activeId = transitionId || transition?.id
    if (!activeId) return
    setIsSavingDrafts(true)
    setError(null)
    setSuccessMsg(null)
    try {
      const payload = decisions
        .filter((d) => !d.is_finalized)
        .map((d) => ({
          id: d.id,
          student_id: d.student_id,
          decision: d.decision,
          destination_class_id: d.destination_class || null,
          destination_section_id: d.destination_section || null,
          source_academic_year_id: d.source_academic_year_id || transition?.source_academic_year,
          source_section_id: d.source_section_id,
          reason: d.reason || '',
        }))

      if (payload.length === 0) {
        setSuccessMsg('No unfinalized draft changes to save.')
        return
      }

      const meta = {
        academic_year_id: selectedAcademicYearId || transition?.source_academic_year,
        academic_class_id: selectedClassId || undefined,
        section_id: selectedSectionId || undefined,
      }

      await promotionsApi.saveDecisions(activeId, payload, meta)
      setHasUnsavedChanges(false)
      setSuccessMsg(`Successfully saved ${payload.length} student placement drafts!`)
      await loadDecisions(activeId)
    } catch (err) {
      const msg = err.response?.data?.detail || err.response?.data?.decisions || err.message
      setError(typeof msg === 'object' ? JSON.stringify(msg) : msg)
    } finally {
      setIsSavingDrafts(false)
    }
  }

  // Preview promotion confirmation
  const handlePreviewConfirmation = async () => {
    const activeId = transitionId || transition?.id
    if (!activeId) return
    setError(null)
    try {
      if (hasUnsavedChanges) {
        await handleSaveDrafts()
      }

      let summary
      if (selectedClassId) {
        summary = await promotionsApi.previewClassPromotion(activeId, selectedClassId)
      } else {
        summary = await promotionsApi.previewWholeSchoolPromotion(activeId)
      }
      setPreviewSummary(summary)
      setIsPreviewOpen(true)
    } catch (err) {
      setError(err.response?.data?.detail || err.message)
    }
  }

  // Confirm promotion execution
  const handleConfirmPromotion = async () => {
    const activeId = transitionId || transition?.id
    if (!activeId) return
    setIsConfirming(true)
    setError(null)
    try {
      if (selectedClassId) {
        await promotionsApi.confirmClassPromotion(activeId, selectedClassId)
        setSuccessMsg('Class promotion successfully confirmed and enacted into enrolments!')
      } else {
        await promotionsApi.confirmWholeSchoolPromotion(activeId)
        setSuccessMsg('Whole-school promotion successfully confirmed and enacted into enrolments!')
      }
      setIsPreviewOpen(false)
      await loadDecisions(activeId)
    } catch (err) {
      setError(err.response?.data?.detail || err.message)
    } finally {
      setIsConfirming(false)
    }
  }

  // Bulk Apply
  const handleBulkApply = () => {
    if (selectedIds.size === 0) return

    setDecisions((prev) =>
      prev.map((item) => {
        if (!selectedIds.has(item.id) || item.is_finalized) return item
        const updated = { ...item, decision: bulkDecision }

        if (bulkDecision === 'PROMOTED' || bulkDecision === 'RETAINED') {
          if (bulkClassId) {
            updated.destination_class = bulkClassId
            const destCls = destinationClasses.find((c) => c.id === bulkClassId)
            updated.destination_class_name = destCls ? (destCls.class_grade_name || destCls.name) : ''
          }
          if (bulkSectionId) {
            updated.destination_section = bulkSectionId
            const secs = sectionsByClass[bulkClassId] || []
            const secObj = secs.find((s) => s.id === bulkSectionId)
            updated.destination_section_name = secObj ? secObj.name : ''
          }
        } else {
          updated.destination_class = null
          updated.destination_section = null
          updated.destination_class_name = ''
          updated.destination_section_name = ''
        }

        if (bulkReason.trim()) {
          updated.reason = bulkReason.trim()
        }

        return updated
      })
    )
    setHasUnsavedChanges(true)
    setSuccessMsg(`Applied bulk placement to ${selectedIds.size} student(s). Remember to click "Save Drafts"!`)
  }

  const handleToggleSelect = (id) => {
    setSelectedIds((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  // If no transitions exist at all
  if (!isLoading && allTransitions.length === 0) {
    return (
      <div className="space-y-6">
        <div className="bg-background rounded-2xl border border-border shadow-2xs p-12 text-center space-y-4">
          <div className="h-12 w-12 bg-amber-50 text-amber-600 rounded-xl mx-auto flex items-center justify-center">
            <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          </div>
          <h2 className="text-lg font-bold text-foreground">No Promotion Transition Configured</h2>
          <p className="text-sm text-muted-foreground max-w-md mx-auto">
            You need to start or select an academic year promotion transition session before processing student decisions.
          </p>
          <div>
            <Link
              to="/promotions"
              className="inline-block px-4 py-2 text-sm font-semibold text-white bg-primary hover:bg-primary/90 rounded-xl shadow-xs transition"
            >
              Go to Promotion Dashboard
            </Link>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Breadcrumb & Navigation */}
      <div className="flex items-center space-x-2 text-xs text-muted-foreground">
        <Link to="/promotions" className="hover:text-foreground transition flex items-center">
          &larr; Return to Promotion Dashboard
        </Link>
        <span>/</span>
        <span className="text-foreground font-medium">Placement Decisions Processing</span>
      </div>

      {/* Header & Sticky Actions Bar */}
      <div className="bg-background rounded-2xl border border-border shadow-2xs p-5 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center gap-3 flex-wrap">
            <h1 className="text-xl font-bold tracking-tight text-foreground">
              Student Promotion Processing
            </h1>
            {allTransitions.length > 1 ? (
              <AppSelect
                value={transition?.id || ''}
                onChange={(e) => {
                  setSearchParams({ transition: e.target.value })
                }}
                className="px-2.5 py-1 text-xs font-semibold text-primary bg-primary/10 border border-primary/30 rounded-xl outline-none"
              >
                {allTransitions.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.source_academic_year_name} &rarr; {t.destination_academic_year_name} ({t.status === 'COMPLETED' ? 'Completed' : 'In Progress'})
                  </option>
                ))}
              </AppSelect>
            ) : transition ? (
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-primary/10 text-primary border border-primary/30">
                {transition.source_academic_year_name} &rarr; {transition.destination_academic_year_name}
              </span>
            ) : null}
          </div>
          <p className="text-xs text-muted-foreground mt-0.5">
            Decide individual placements: Promoted, Retained, Transferred Out, or Withdrawn.
          </p>
        </div>

        <div className="flex items-center space-x-2 shrink-0">
          <button
            onClick={handleSaveDrafts}
            disabled={isSavingDrafts || !hasUnsavedChanges}
            className="px-4 py-2 text-xs font-semibold text-foreground bg-background hover:bg-muted/50 border border-border rounded-xl shadow-2xs disabled:opacity-50 transition flex items-center"
          >
            {isSavingDrafts ? 'Saving...' : 'Save Drafts'}
            {hasUnsavedChanges && <span className="ml-1.5 w-2 h-2 rounded-full bg-amber-500 animate-pulse" />}
          </button>

          <button
            onClick={handlePreviewConfirmation}
            className="px-4 py-2 text-xs font-semibold text-white bg-primary hover:bg-primary/90 rounded-xl shadow-xs transition flex items-center"
          >
            <svg className="w-4 h-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
            Review & Confirm Placements
          </button>
        </div>
      </div>

      {/* Alerts */}
      {error && (
        <div className="p-4 bg-destructive/10 border border-destructive/30 rounded-xl text-xs text-destructive flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="font-semibold text-destructive hover:text-destructive">
            Dismiss
          </button>
        </div>
      )}
      {successMsg && (
        <div className="p-4 bg-primary/10 border border-primary/30 rounded-xl text-xs text-primary flex items-center justify-between">
          <span>{successMsg}</span>
          <button onClick={() => setSuccessMsg(null)} className="font-semibold text-emerald-500 hover:text-primary">
            Dismiss
          </button>
        </div>
      )}

      {/* Filter and Mode Bar */}
      <div className="bg-background rounded-2xl border border-border shadow-2xs p-4 space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
          {/* 1. Academic Year Filter */}
          <div>
            <label className="block text-[11px] font-semibold text-muted-foreground mb-1">Academic Year</label>
            <AppSelect
              value={selectedAcademicYearId || transition?.source_academic_year || ''}
              onChange={(e) => handleAcademicYearChange(e.target.value)}
              className="w-full px-3 py-1.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition font-medium"
            >
              {academicYears.length > 0 ? (
                academicYears.map((ay) => (
                  <option key={ay.id} value={ay.id}>
                    {ay.name}
                  </option>
                ))
              ) : transition ? (
                <option value={transition.source_academic_year}>{transition.source_academic_year_name}</option>
              ) : (
                <option value="">No academic year</option>
              )}
            </AppSelect>
          </div>

          {/* 2. Class / Grade Filter */}
          <div>
            <label className="block text-[11px] font-semibold text-muted-foreground mb-1">Class / Grade</label>
            <AppSelect
              value={selectedClassId}
              onChange={(e) => handleClassChange(e.target.value)}
              className="w-full px-3 py-1.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition font-medium"
            >
              <option value="">All Classes (Whole School)</option>
              {sourceClasses.map((sc) => (
                <option key={sc.id} value={sc.id}>
                  {sc.class_grade_name || sc.name}
                </option>
              ))}
            </AppSelect>
          </div>

          {/* 3. Section Filter (dynamically populated based on selected class) */}
          <div>
            <label className="block text-[11px] font-semibold text-muted-foreground mb-1">Section</label>
            <AppSelect
              value={selectedSectionId}
              onChange={(e) => handleSectionChange(e.target.value)}
              disabled={!selectedClassId}
              className="w-full px-3 py-1.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition disabled:opacity-50 disabled:bg-muted/50 font-medium"
            >
              <option value="">{selectedClassId ? 'All Sections' : 'Select Class First'}</option>
              {sourceSections.map((sec) => (
                <option key={sec.id} value={sec.id}>
                  Section {sec.name}
                </option>
              ))}
            </AppSelect>
          </div>

          {/* 4. Decision Filter */}
          <div>
            <label className="block text-[11px] font-semibold text-muted-foreground mb-1">Decision Filter</label>
            <AppSelect
              value={filterDecision}
              onChange={(e) => {
                setFilterDecision(e.target.value)
                setCurrentPage(1)
              }}
              className="w-full px-3 py-1.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
            >
              <option value="">All Decisions</option>
              <option value="PENDING">Pending Decision</option>
              <option value="PROMOTED">Promoted</option>
              <option value="RETAINED">Retained</option>
              <option value="TRANSFERRED_OUT">Transferred Out</option>
              <option value="WITHDRAWN">Withdrawn</option>
              <option value="GRADUATED">Graduation (Alumni)</option>
            </AppSelect>
          </div>

          {/* 5. Confirmation Status */}
          <div>
            <label className="block text-[11px] font-semibold text-muted-foreground mb-1">Confirmation Status</label>
            <AppSelect
              value={filterFinalized}
              onChange={(e) => {
                setFilterFinalized(e.target.value)
                setCurrentPage(1)
              }}
              className="w-full px-3 py-1.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
            >
              <option value="">All Records</option>
              <option value="false">Draft (Unconfirmed)</option>
              <option value="true">Finalized (Enacted)</option>
            </AppSelect>
          </div>

          {/* 6. Search Student */}
          <div>
            <label className="block text-[11px] font-semibold text-muted-foreground mb-1">Search Student</label>
            <div className="relative">
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => {
                  setSearchQuery(e.target.value)
                  setCurrentPage(1)
                }}
                placeholder="Name or admission no..."
                className="w-full pl-8 pr-3 py-1.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
              />
              <svg className="w-4 h-4 text-muted-foreground absolute left-2.5 top-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
            </div>
          </div>
        </div>

        {/* Section Bulk Selection Shortcut & Status Toolbar */}
        <div className="pt-2 border-t border-border flex flex-wrap items-center justify-between gap-2 text-xs">
          <div className="flex items-center gap-3">
            <span className="text-muted-foreground">
              Total Students: <strong className="text-foreground">{filteredDecisions.length}</strong>
            </span>
            <span className="text-muted-foreground/70">|</span>
            <span className="text-primary">
              Selected: <strong className="text-primary">{selectedIds.size}</strong>
            </span>
            {selectedSectionId && (
              <>
                <span className="text-muted-foreground/70">|</span>
                <span className="text-muted-foreground">
                  Section: <strong>Section {sourceSections.find(s => s.id === selectedSectionId)?.name || ''}</strong>
                </span>
              </>
            )}
          </div>

          <div className="flex items-center gap-2">
            {eligibleCount > 0 && (
              <button
                type="button"
                onClick={handleSelectAllSection}
                className="px-2.5 py-1 text-[11px] font-semibold text-primary bg-primary/10 hover:bg-primary/15 border border-primary/30 rounded-lg transition"
              >
                {selectedSectionId ? `Select All in Section (${eligibleCount})` : `Select All Eligible (${eligibleCount})`}
              </button>
            )}
            {selectedIds.size > 0 && (
              <button
                type="button"
                onClick={handleClearSelection}
                className="px-2.5 py-1 text-[11px] font-medium text-muted-foreground hover:text-foreground bg-muted hover:bg-muted rounded-lg transition"
              >
                Clear Selection
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Bulk Action Bar */}
      {selectedIds.size > 0 && (
        <div className="bg-primary/10/80 border border-primary/30 rounded-2xl p-4 flex flex-wrap items-center justify-between gap-3 animate-in fade-in duration-150">
          <div className="flex items-center space-x-2 text-xs font-semibold text-primary">
            <span className="w-5 h-5 rounded-full bg-primary text-white flex items-center justify-center text-[10px]">
              {selectedIds.size}
            </span>
            <span>students selected for bulk placement (out of {filteredDecisions.length} total):</span>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <AppSelect
              value={bulkDecision}
              onChange={(e) => setBulkDecision(e.target.value)}
              className="px-2.5 py-1 text-xs border border-primary/30 rounded-lg bg-background outline-none"
            >
              <option value="PROMOTED">Promoted</option>
              <option value="RETAINED">Retained</option>
              <option value="TRANSFERRED_OUT">Transferred Out</option>
              <option value="WITHDRAWN">Withdrawn</option>
              <option value="GRADUATED">Graduation (Alumni)</option>
            </AppSelect>

            {(bulkDecision === 'PROMOTED' || bulkDecision === 'RETAINED') && (
              <>
                <AppSelect
                  value={bulkClassId}
                  onChange={(e) => {
                    setBulkClassId(e.target.value)
                    const secs = sectionsByClass[e.target.value] || []
                    setBulkSectionId(secs[0]?.id || '')
                  }}
                  className="px-2.5 py-1 text-xs border border-primary/30 rounded-lg bg-background outline-none"
                >
                  <option value="">Destination Class...</option>
                  {destinationClasses.map((dc) => (
                    <option key={dc.id} value={dc.id}>
                      {dc.class_grade_name || dc.name}
                    </option>
                  ))}
                </AppSelect>

                <AppSelect
                  value={bulkSectionId}
                  onChange={(e) => setBulkSectionId(e.target.value)}
                  disabled={!bulkClassId}
                  className="px-2.5 py-1 text-xs border border-primary/30 rounded-lg bg-background outline-none disabled:opacity-50"
                >
                  <option value="">Section...</option>
                  {(sectionsByClass[bulkClassId] || []).map((sec) => (
                    <option key={sec.id} value={sec.id}>
                      Section {sec.name}
                    </option>
                  ))}
                </AppSelect>
              </>
            )}

            <input
              type="text"
              value={bulkReason}
              onChange={(e) => setBulkReason(e.target.value)}
              placeholder="Reason (if non-standard)..."
              className="px-2.5 py-1 text-xs border border-primary/30 rounded-lg bg-background outline-none w-44"
            />

            <button
              onClick={handleBulkApply}
              className="px-3 py-1 text-xs font-semibold text-white bg-primary hover:bg-primary/90 rounded-lg shadow-2xs transition"
            >
              Apply to Selected
            </button>
          </div>
        </div>
      )}

      {/* Decisions Interactive Table */}
      <div className="bg-background rounded-2xl border border-border shadow-2xs overflow-hidden">
        <div className="px-5 py-3 border-b border-border flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
          <div className="flex items-center gap-3">
            <span>
              Showing <strong className="text-foreground">{filteredDecisions.length === 0 ? 0 : (currentPage - 1) * (pageSize === 'all' ? filteredDecisions.length : pageSize) + 1} - {pageSize === 'all' ? filteredDecisions.length : Math.min(currentPage * pageSize, filteredDecisions.length)}</strong> of <strong className="text-foreground">{filteredDecisions.length}</strong> students
            </span>
            <span className="text-muted-foreground/70">|</span>
            <span className="text-primary font-semibold">
              {selectedIds.size} selected
            </span>
          </div>

          {hasUnsavedChanges && (
            <span className="text-amber-600 font-semibold flex items-center">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-500 mr-1.5" />
              Unsaved draft changes exist
            </span>
          )}
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-xs text-left">
            <thead className="bg-muted/50 text-foreground font-semibold uppercase tracking-wider text-[11px]">
              <tr>
                <th className="px-3 py-3 w-10 text-center">
                  <input
                    type="checkbox"
                    ref={(el) => {
                      if (el) el.indeterminate = isIndeterminate
                    }}
                    onChange={handleSelectAll}
                    checked={isAllSelected}
                    title="Select all eligible students across all pages"
                    className="rounded text-primary focus:ring-ring cursor-pointer"
                  />
                </th>
                <th className="px-3 py-3">Student</th>
                <th className="px-3 py-3">Source Enrolment</th>
                <th className="px-3 py-3 min-w-[150px]">Placement Outcome</th>
                <th className="px-3 py-3 min-w-[160px]">Destination Class</th>
                <th className="px-3 py-3 min-w-[130px]">Destination Section</th>
                <th className="px-3 py-3 min-w-[180px]">Justification Reason</th>
                <th className="px-3 py-3 text-center">Status</th>
                <th className="px-3 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-background">
              {paginatedDecisions.map((row) => {
                const isFinalized = row.is_finalized
                const isSelected = selectedIds.has(row.id)
                const isDestRequired = row.decision === 'PROMOTED' || row.decision === 'RETAINED'
                const isReasonRequired =
                  row.decision === 'RETAINED' ||
                  row.decision === 'TRANSFERRED_OUT' ||
                  row.decision === 'WITHDRAWN' ||
                  row.decision === 'GRADUATED'
                const hasReasonMissing = isReasonRequired && (!row.reason || !row.reason.trim())

                const destSections =
                  sectionsByClass[row.destination_class] ||
                  destinationClasses.find((dc) => dc.id === row.destination_class)?.sections ||
                  []

                return (
                  <tr
                    key={row.id}
                    className={`hover:bg-muted/50 transition ${
                      isSelected ? 'bg-primary/10/30' : isFinalized ? 'bg-muted/50' : ''
                    }`}
                  >
                    <td className="px-3 py-3 text-center">
                      <input
                        type="checkbox"
                        disabled={isFinalized}
                        checked={isSelected}
                        onChange={() => handleToggleSelect(row.id)}
                        className="rounded text-primary focus:ring-ring disabled:opacity-40"
                      />
                    </td>

                    {/* Student Info */}
                    <td className="px-3 py-3">
                      <p className="font-bold text-foreground">{row.student_name}</p>
                      <p className="font-mono text-muted-foreground text-[11px]">{row.admission_number}</p>
                    </td>

                    {/* Source Enrolment */}
                    <td className="px-3 py-3">
                      <p className="text-foreground font-medium">
                        {row.source_class_name} - {row.source_section_name}
                      </p>
                      <p className="text-muted-foreground text-[11px]">
                        Roll No: {row.source_roll_number || '—'}
                      </p>
                    </td>

                    {/* Decision Outcome Selector */}
                    <td className="px-3 py-3">
                      {isFinalized ? (
                        <span
                          className={`inline-block px-2.5 py-1 rounded-full text-[11px] font-bold ${
                            row.decision === 'PROMOTED'
                              ? 'bg-primary/15 text-primary'
                              : row.decision === 'RETAINED'
                              ? 'bg-blue-100 text-blue-800'
                              : row.decision === 'TRANSFERRED_OUT'
                              ? 'bg-purple-100 text-purple-800'
                              : 'bg-rose-100 text-rose-800'
                          }`}
                        >
                          {row.decision}
                        </span>
                      ) : (
                        <AppSelect
                          value={row.decision}
                          onChange={(e) => handleCellChange(row.id, 'decision', e.target.value)}
                          className={`w-full px-2 py-1.5 text-xs rounded-lg border font-semibold outline-none transition ${
                            row.decision === 'PENDING'
                              ? 'border-amber-300 bg-amber-50/50 text-amber-800'
                              : row.decision === 'PROMOTED'
                              ? 'border-emerald-300 bg-primary/10/50 text-primary'
                              : row.decision === 'RETAINED'
                              ? 'border-blue-300 bg-blue-50/50 text-blue-800'
                              : 'border-border bg-muted/50 text-foreground'
                          }`}
                        >
                          <option value="PENDING">Pending Decision</option>
                          <option value="PROMOTED">Promoted</option>
                          <option value="RETAINED">Retained</option>
                          <option value="TRANSFERRED_OUT">Transferred Out</option>
                          <option value="WITHDRAWN">Withdrawn</option>
                          <option value="GRADUATED">Graduation (Alumni)</option>
                        </AppSelect>
                      )}
                    </td>

                    {/* Destination Class Dropdown */}
                    <td className="px-3 py-3">
                      {isFinalized ? (
                        <span className="text-foreground font-medium">
                          {row.destination_class_name || '—'}
                        </span>
                      ) : isDestRequired ? (
                        <AppSelect
                          value={row.destination_class || ''}
                          onChange={(e) => handleCellChange(row.id, 'destination_class', e.target.value)}
                          className="w-full px-2 py-1.5 text-xs rounded-lg border border-border outline-none focus:border-primary font-medium bg-background"
                        >
                          <option value="">Select target class...</option>
                          {destinationClasses.map((dc) => (
                            <option key={dc.id} value={dc.id}>
                              {dc.class_grade_name || dc.name}
                            </option>
                          ))}
                        </AppSelect>
                      ) : (
                        <span className="text-muted-foreground/70 italic">Not applicable</span>
                      )}
                    </td>

                    {/* Destination Section Dropdown */}
                    <td className="px-3 py-3">
                      {isFinalized ? (
                        <span className="text-foreground font-medium">
                          {row.destination_section_name ? `Section ${row.destination_section_name}` : '—'}
                        </span>
                      ) : isDestRequired ? (
                        <AppSelect
                          value={row.destination_section || ''}
                          onChange={(e) => handleCellChange(row.id, 'destination_section', e.target.value)}
                          disabled={!row.destination_class}
                          className="w-full px-2 py-1.5 text-xs rounded-lg border border-border outline-none focus:border-primary disabled:opacity-50 font-medium bg-background"
                        >
                          <option value="">Select section...</option>
                          {destSections.map((sec) => (
                            <option key={sec.id} value={sec.id}>
                              Section {sec.name}
                            </option>
                          ))}
                        </AppSelect>
                      ) : (
                        <span className="text-muted-foreground/70 italic">Not applicable</span>
                      )}
                    </td>

                    {/* Reason */}
                    <td className="px-3 py-3">
                      {isFinalized ? (
                        <span className="text-muted-foreground truncate block max-w-xs" title={row.reason}>
                          {row.reason || '—'}
                        </span>
                      ) : (
                        <input
                          type="text"
                          value={row.reason || ''}
                          onChange={(e) => handleCellChange(row.id, 'reason', e.target.value)}
                          placeholder={isReasonRequired ? 'Mandatory reason...' : 'Optional remark...'}
                          className={`w-full px-2 py-1.5 text-xs rounded-lg border outline-none transition ${
                            hasReasonMissing
                              ? 'border-red-300 bg-destructive/10/50 placeholder-red-400'
                              : 'border-border'
                          }`}
                        />
                      )}
                    </td>

                    {/* Status Pill */}
                    <td className="px-3 py-3 text-center">
                      <span
                        className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                          isFinalized
                            ? 'bg-primary/15 text-primary border border-primary/30'
                            : 'bg-amber-100 text-amber-800 border border-amber-200'
                        }`}
                      >
                        {isFinalized ? 'Finalized' : 'Draft'}
                      </span>
                    </td>

                    {/* Actions */}
                    <td className="px-3 py-3 text-right">
                      {isFinalized ? (
                        <button
                          type="button"
                          onClick={() => setChangeDecisionRecord(row)}
                          className="px-2.5 py-1 text-xs font-semibold text-amber-700 bg-amber-50 hover:bg-amber-100 border border-amber-200 rounded-lg transition whitespace-nowrap"
                        >
                          Change Decision
                        </button>
                      ) : (
                        <span className="text-muted-foreground text-[11px]">Draft</span>
                      )}
                    </td>
                  </tr>
                )
              })}

              {filteredDecisions.length === 0 && (
                <tr>
                  <td colSpan={9} className="py-12 text-center text-muted-foreground">
                    No student promotion records match the selected filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Bar */}
        {filteredDecisions.length > 0 && (
          <div className="px-5 py-3 border-t border-border bg-muted/50 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-muted-foreground">
            <div className="flex items-center gap-2">
              <span>Rows per page:</span>
              <AppSelect
                value={pageSize}
                onChange={(e) => {
                  const val = e.target.value === 'all' ? 'all' : Number(e.target.value)
                  setPageSize(val)
                  setCurrentPage(1)
                }}
                className="px-2 py-1 border border-border rounded-lg bg-background outline-none font-medium"
              >
                <option value={25}>25</option>
                <option value={50}>50</option>
                <option value={100}>100</option>
                <option value="all">All ({filteredDecisions.length})</option>
              </AppSelect>
              <span className="text-muted-foreground ml-2">
                Page {currentPage} of {totalPages}
              </span>
            </div>

            {pageSize !== 'all' && totalPages > 1 && (
              <div className="flex items-center space-x-1">
                <button
                  type="button"
                  onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                  disabled={currentPage <= 1}
                  className="px-2.5 py-1 rounded-lg border border-border bg-background text-foreground hover:bg-muted/50 disabled:opacity-40 disabled:cursor-not-allowed transition"
                >
                  &larr; Prev
                </button>
                <span className="px-2 text-muted-foreground font-medium">
                  {currentPage} / {totalPages}
                </span>
                <button
                  type="button"
                  onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                  disabled={currentPage >= totalPages}
                  className="px-2.5 py-1 rounded-lg border border-border bg-background text-foreground hover:bg-muted/50 disabled:opacity-40 disabled:cursor-not-allowed transition"
                >
                  Next &rarr;
                </button>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Modals */}
      <PromotionPreviewModal
        isOpen={isPreviewOpen}
        onClose={() => setIsPreviewOpen(false)}
        onConfirm={handleConfirmPromotion}
        summary={previewSummary}
        title={selectedClassId ? 'Confirm Class Promotion' : 'Confirm Whole-School Promotion'}
        isConfirming={isConfirming}
      />

      <ChangeDecisionModal
        isOpen={!!changeDecisionRecord}
        onClose={() => setChangeDecisionRecord(null)}
        decisionRecord={changeDecisionRecord}
        destinationClasses={destinationClasses}
        destinationYearId={transition?.destination_academic_year}
        onSuccess={async (decisionId, payload) => {
          await promotionsApi.changeFinalizedDecision(decisionId, payload)
          setSuccessMsg('Successfully altered finalized placement decision and recorded in audit history!')
          const activeId = transitionId || transition?.id
          await loadDecisions(activeId)
        }}
      />
    </div>
  )
}
