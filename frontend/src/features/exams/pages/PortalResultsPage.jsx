import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useChild } from '../../auth/context/ChildContext'
import examsApi from '../api/examsApi'
import PaginationBar from '../components/PaginationBar'

export default function PortalResultsPage() {
  const { selectedChildId } = useChild()
  const [previewHtml, setPreviewHtml] = useState('')
  const [page, setPage] = useState(1)

  const { data: results = [], isLoading } = useQuery({
    queryKey: ['portal-results', selectedChildId],
    queryFn: () => examsApi.getPortalResults(selectedChildId ? { child_id: selectedChildId } : {}),
  })

  return (
    <div className="space-y-6">
      <div className="bg-background p-5 rounded-2xl border border-border">
        <h1 className="text-xl font-bold text-foreground">Examination Results &amp; Report Cards</h1>
        <p className="text-xs text-muted-foreground">Published examination results across academic years</p>
      </div>

      <div className="bg-background rounded-2xl border border-border overflow-hidden">
        {isLoading ? (
          <div className="p-6 text-xs text-muted-foreground">Loading published results...</div>
        ) : results.length === 0 ? (
          <div className="p-8 text-center text-xs text-muted-foreground">No published examination results available yet.</div>
        ) : (
          <table className="w-full text-left text-xs">
            <thead className="bg-muted/50 border-b text-muted-foreground uppercase">
              <tr>
                <th className="py-3 px-4">Student</th>
                <th className="py-3 px-4">Academic Year</th>
                <th className="py-3 px-4">Exam</th>
                <th className="py-3 px-4">Class &amp; Section</th>
                <th className="py-3 px-4">Percentage</th>
                <th className="py-3 px-4">Result</th>
                <th className="py-3 px-4 text-right">Report Card</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {results.slice((page - 1) * 20, page * 20).map((r) => (
                <tr key={r.report_card_id}>
                  <td className="py-3 px-4 font-semibold">{r.student_name}</td>
                  <td className="py-3 px-4">{r.academic_year}</td>
                  <td className="py-3 px-4 font-medium">{r.exam_name}</td>
                  <td className="py-3 px-4">{r.class_name} - {r.section_name}</td>
                  <td className="py-3 px-4 font-semibold">{r.percentage != null ? `${r.percentage}%` : '—'}</td>
                  <td className="py-3 px-4">
                    <span className={`px-2 py-0.5 rounded-full font-bold text-[11px] ${
                      r.result === 'PASS' ? 'bg-primary/15 text-primary' : 'bg-rose-100 text-rose-700'
                    }`}>
                      {r.result}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-right space-x-3">
                    <button
                      type="button"
                      onClick={async () => {
                        const d = await examsApi.getPortalResultDetail(r.report_card_id)
                        setPreviewHtml(d.html)
                      }}
                      className="text-primary font-semibold hover:underline"
                    >
                      View
                    </button>
                    <button
                      type="button"
                      onClick={() => examsApi.downloadPortalResultPdf(r.report_card_id, `report-card-${r.admission_number}.pdf`)}
                      className="text-primary font-semibold hover:underline"
                    >
                      Download PDF ↓
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <PaginationBar
          page={page}
          totalPages={Math.ceil(results.length / 20)}
          count={results.length}
          hasPrev={page > 1}
          hasNext={page * 20 < results.length}
          onPageChange={setPage}
        />
      </div>

      {previewHtml && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-background rounded-2xl max-w-4xl w-full max-h-[90vh] flex flex-col overflow-hidden">
            <div className="px-5 py-3 border-b flex items-center justify-between">
              <span className="font-bold text-sm">Official Report Card</span>
              <button type="button" onClick={() => setPreviewHtml('')} className="text-xs font-semibold text-muted-foreground hover:text-foreground">Close ✕</button>
            </div>
            <iframe title="Official Report Card" srcDoc={previewHtml} className="w-full h-[75vh] border-0" />
          </div>
        </div>
      )}
    </div>
  )
}
