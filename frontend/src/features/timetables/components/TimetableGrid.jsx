export default function TimetableGrid({
  periods = [],
  workingDays = [],
  entries = [],
  onSlotClick = null,
  readOnly = true,
  title = '',
  subtitle = '',
}) {
  // Map entries by key `${day_of_week}_${period_id}`
  const entryMap = {}
  entries.forEach((e) => {
    const pId = e.period ? (typeof e.period === 'object' ? e.period.id : e.period) : null
    if (pId && e.day_of_week !== undefined) {
      entryMap[`${e.day_of_week}_${pId}`] = e
    }
  })

  const getPeriodTypeBadge = (type) => {
    switch (type) {
      case 'BREAK':
        return <span className="text-[10px] uppercase font-semibold tracking-wider text-amber-700 bg-amber-100 px-2 py-0.5 rounded-full">Break</span>
      case 'LUNCH':
        return <span className="text-[10px] uppercase font-semibold tracking-wider text-orange-700 bg-orange-100 px-2 py-0.5 rounded-full">Lunch</span>
      case 'ASSEMBLY':
        return <span className="text-[10px] uppercase font-semibold tracking-wider text-blue-700 bg-blue-100 px-2 py-0.5 rounded-full">Assembly</span>
      default:
        return null
    }
  }

  return (
    <div className="bg-white rounded-xl shadow-xs border border-slate-200 overflow-hidden print:border-none print:shadow-none">
      {/* Schedule Header for Print / Display */}
      {(title || subtitle) && (
        <div className="px-6 py-4 border-b border-slate-200 bg-slate-50/50 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-semibold text-slate-900">{title}</h3>
            {subtitle && <p className="text-xs text-slate-500 mt-0.5">{subtitle}</p>}
          </div>
          <div className="text-xs text-slate-400 print:text-slate-600 font-medium">
            Academic Schedule
          </div>
        </div>
      )}

      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse min-w-[700px]">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-600 uppercase tracking-wider">
              <th className="py-3 px-4 w-36 border-r border-slate-200">Timing & Period</th>
              {workingDays.map((wd) => (
                <th key={wd.day} className="py-3 px-4 text-center border-r border-slate-200 last:border-r-0">
                  <span className="block text-slate-700 font-semibold">{wd.name}</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 text-sm">
            {periods.length === 0 ? (
              <tr>
                <td colSpan={workingDays.length + 1} className="py-12 text-center text-slate-500">
                  No period structure configured for this schedule.
                </td>
              </tr>
            ) : (
              periods.map((period) => {
                const isNonTeaching = period.period_type !== 'TEACHING'

                if (isNonTeaching) {
                  return (
                    <tr key={period.id} className="bg-amber-50/50 text-amber-900 font-medium border-y border-amber-200/60">
                      <td className="py-2.5 px-4 bg-amber-100/40 border-r border-amber-200/60">
                        <div className="text-xs font-semibold text-amber-900">{period.name}</div>
                        <div className="text-[11px] text-amber-700">
                          {period.start_time} - {period.end_time}
                        </div>
                      </td>
                      <td colSpan={workingDays.length} className="py-2.5 px-4 text-center">
                        <div className="flex items-center justify-center gap-2">
                          {getPeriodTypeBadge(period.period_type)}
                          <span className="text-xs font-semibold tracking-wide text-amber-800 uppercase">
                            {period.name} ({period.start_time} - {period.end_time})
                          </span>
                        </div>
                      </td>
                    </tr>
                  )
                }

                return (
                  <tr key={period.id} className="hover:bg-slate-50/50 transition">
                    {/* Period Time Column */}
                    <td className="py-3 px-4 bg-slate-50/75 border-r border-slate-200 align-top">
                      <div className="text-xs font-semibold text-slate-800">{period.name}</div>
                      <div className="text-[11px] text-slate-500 font-mono mt-0.5">
                        {period.start_time} - {period.end_time}
                      </div>
                    </td>

                    {/* Day Slot Columns */}
                    {workingDays.map((wd) => {
                      const entry = entryMap[`${wd.day}_${period.id}`]
                      const isClickable = !readOnly && onSlotClick

                      return (
                        <td
                          key={wd.day}
                          onClick={() => isClickable && onSlotClick(wd.day, period, entry)}
                          className={`py-2 px-3 border-r border-slate-200 last:border-r-0 align-top transition ${
                            isClickable ? 'cursor-pointer hover:bg-indigo-50/50 group' : ''
                          }`}
                        >
                          {entry ? (
                            <div className="p-2.5 rounded-lg bg-white border border-slate-200 shadow-2xs hover:shadow-xs transition space-y-1">
                              <div className="flex items-center justify-between gap-1">
                                <span className="font-semibold text-xs text-indigo-700 bg-indigo-50 px-2 py-0.5 rounded-md tracking-wide">
                                  {entry.subject_details?.code || entry.subject_details?.name || 'Subject'}
                                </span>
                                {entry.room_details && (
                                  <span className="text-[10px] font-medium text-slate-600 bg-slate-100 px-1.5 py-0.5 rounded">
                                    {entry.room_details.name}
                                  </span>
                                )}
                              </div>
                              <div className="text-xs font-semibold text-slate-900 line-clamp-1">
                                {entry.subject_details?.name}
                              </div>
                              <div className="text-[11px] text-slate-500 flex items-center gap-1">
                                <svg className="w-3 h-3 text-slate-400 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                                </svg>
                                <span className="truncate">{entry.teacher_details?.full_name || 'Staff'}</span>
                              </div>
                              {entry.remarks && (
                                <div className="text-[10px] text-slate-400 italic truncate pt-0.5">
                                  {entry.remarks}
                                </div>
                              )}
                            </div>
                          ) : isClickable ? (
                            <div className="h-full min-h-[58px] rounded-lg border border-dashed border-slate-200 flex flex-col items-center justify-center text-slate-400 group-hover:border-indigo-400 group-hover:text-indigo-600 transition p-2">
                              <span className="text-xs font-medium">+ Assign</span>
                            </div>
                          ) : (
                            <div className="h-full min-h-[58px] flex items-center justify-center text-slate-300 text-xs">
                              -
                            </div>
                          )}
                        </td>
                      )
                    })}
                  </tr>
                )
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
