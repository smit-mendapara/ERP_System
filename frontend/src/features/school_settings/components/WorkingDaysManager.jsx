import React, { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import schoolSettingsApi from '../api/schoolSettingsApi'
import Button from '@/components/ui/AppButton'
import Alert from '@/components/ui/AppAlert'
import Badge from '@/components/ui/AppBadge'

export function WorkingDaysManager() {
  const queryClient = useQueryClient()
  const [daysState, setDaysState] = useState([])
  const [feedback, setFeedback] = useState(null)

  const { data: days, isLoading, isError, error } = useQuery({
    queryKey: ['workingDays'],
    queryFn: schoolSettingsApi.getWorkingDays,
  })

  useEffect(() => {
    if (days) {
      setDaysState(days)
    }
  }, [days])

  const mutation = useMutation({
    mutationFn: schoolSettingsApi.updateWorkingDays,
    onSuccess: (updatedDays) => {
      queryClient.setQueryData(['workingDays'], updatedDays)
      setDaysState(updatedDays)
      setFeedback({ type: 'success', message: 'Working days configuration saved successfully.' })
    },
    onError: (err) => {
      setFeedback({ type: 'error', message: err.response?.data?.detail || 'Failed to update working days.' })
    },
  })

  const handleToggle = (dayNum) => {
    setDaysState((prev) =>
      prev.map((d) => (d.day === dayNum ? { ...d, is_working_day: !d.is_working_day } : d))
    )
  }

  const handleSave = () => {
    setFeedback(null)
    const payload = daysState.map((d) => ({
      day: d.day,
      is_working_day: d.is_working_day,
    }))
    mutation.mutate(payload)
  }

  if (isLoading) {
    return <div className="p-8 text-center text-sm text-muted-foreground">Loading working days configuration...</div>
  }

  if (isError) {
    return (
      <Alert type="error" title="Failed to Load Working Days">
        {error?.response?.data?.detail || 'Unable to retrieve working days from backend.'}
      </Alert>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-base font-semibold text-foreground">Weekly Working Days Configuration</h3>
        <p className="text-xs text-muted-foreground mt-1">
          Configure which days of the week school operations, classes, and attendance are active.
        </p>
      </div>

      {feedback && (
        <Alert type={feedback.type}>
          {feedback.message}
        </Alert>
      )}

      <div className="divide-y divide-slate-200 border border-border rounded-xl overflow-hidden bg-background shadow-xs">
        {daysState.map((item) => (
          <div key={item.day} className="flex items-center justify-between p-4 hover:bg-muted/50 transition">
            <div className="flex items-center space-x-3">
              <span className="text-sm font-medium text-foreground w-28">{item.day_name}</span>
              <Badge variant={item.is_working_day ? 'success' : 'default'}>
                {item.is_working_day ? 'Active Working Day' : 'Non-Working / Weekend'}
              </Badge>
            </div>
            <button
              type="button"
              onClick={() => handleToggle(item.day)}
              className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-hidden focus:ring-2 focus:ring-indigo-600 focus:ring-offset-2 ${
                item.is_working_day ? 'bg-primary' : 'bg-muted'
              }`}
              role="switch"
              aria-checked={item.is_working_day}
            >
              <span
                className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-background shadow-sm ring-0 transition duration-200 ease-in-out ${
                  item.is_working_day ? 'translate-x-5' : 'translate-x-0'
                }`}
              />
            </button>
          </div>
        ))}
      </div>

      <div className="flex justify-end pt-2">
        <Button onClick={handleSave} loading={mutation.isPending}>
          Save Working Days
        </Button>
      </div>
    </div>
  )
}

export default WorkingDaysManager

