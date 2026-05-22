import React, { useState } from 'react'
import { useParams } from 'react-router-dom'
import { Download, Sparkles, Zap } from 'lucide-react'
import toast from 'react-hot-toast'
import api from '../../api/client'
import { useVoiceRecords } from '../../api/queries'
import { Button } from '../../design-system/Button'
import { Card } from '../../design-system/Card'
import { Stat } from '../../design-system/Stat'
import type { CorroborationResult } from '../../types'

export const CorroborateTab: React.FC = () => {
  const { caseId = '' } = useParams<{ caseId: string }>()
  const { data: voice } = useVoiceRecords(caseId)
  const [result, setResult] = useState<CorroborationResult | null>(null)
  const [running, setRunning] = useState(false)
  const [downloading, setDownloading] = useState(false)

  const run = async () => {
    setRunning(true)
    try {
      const r = await api.post<CorroborationResult>(`/cases/${caseId}/corroborate-source`)
      setResult(r.data)
      const leads = r.data.story_leads?.length ?? 0
      toast.success(leads > 0 ? `${leads} story lead(s) surfaced` : 'Corroboration complete')
    } catch { toast.error('Corroboration failed') }
    finally { setRunning(false) }
  }

  const downloadPdf = async () => {
    setDownloading(true)
    try {
      const r = await api.get(`/cases/${caseId}/story-lead-report.pdf`, { responseType: 'blob' })
      const url = URL.createObjectURL(new Blob([r.data], { type: 'application/pdf' }))
      const a = document.createElement('a')
      a.href = url
      a.download = `story-lead-${caseId}.pdf`
      a.click()
      URL.revokeObjectURL(url)
      toast.success('PDF exported')
    } catch { toast.error('Export failed') }
    finally { setDownloading(false) }
  }

  return (
    <div className="space-y-5">
      <div className="iiq-card p-5 relative overflow-hidden">
        <div className="absolute -inset-1 bg-gradient-aurora opacity-50 pointer-events-none" aria-hidden />
        <div className="relative flex flex-col md:flex-row items-start md:items-center justify-between gap-3">
          <div>
            <h3 className="text-base font-semibold text-zinc-100 flex items-center gap-2">
              <Sparkles size={16} className="text-brand-300" aria-hidden /> Voice ↔ Document Corroboration
            </h3>
            <p className="text-sm text-zinc-400 mt-1 max-w-xl">
              Cross-validates the most recent source-interview transcript against every document
              in the case. Surfaces (a) corroborated entities, (b) uncorroborated claims, (c) ranked story leads.
            </p>
            {voice && voice.length > 0 && (
              <p className="text-2xs text-zinc-500 mt-2">
                Latest transcript: {voice[0].speaker_count} speakers · {voice[0].provider ?? 'unknown'} · {voice[0].transcript_status}
              </p>
            )}
          </div>
          <div className="flex gap-2 shrink-0">
            <Button onClick={run} loading={running} icon={<Zap size={14} />}>Run Corroboration</Button>
            <Button variant="success" onClick={downloadPdf} loading={downloading} icon={<Download size={14} />}>Story-Lead PDF</Button>
          </div>
        </div>
      </div>

      {result && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <Stat label="Documents checked" value={result.documents_checked ?? 0} accent="info" />
            <Stat label="Story leads"       value={result.story_leads?.length ?? 0} accent="warning" />
            <Stat label="Corroborated"      value={result.corroborations?.length ?? 0} accent="success" />
            <Stat label="Chase list"        value={result.uncorroborated?.length ?? 0} accent="danger" />
          </div>

          <Card className="p-5">
            <h4 className="text-sm font-semibold text-zinc-200 mb-3">Story Leads</h4>
            {(result.story_leads ?? []).length === 0 ? (
              <p className="text-sm text-zinc-500">No leads exceeded the corroboration threshold.</p>
            ) : (
              <ul className="space-y-2">
                {result.story_leads!.map((lead, i) => (
                  <li key={i} className="p-3 rounded-lg bg-surface-50/60 border border-surface-300/60">
                    <div className="text-sm font-medium text-zinc-100">{lead.entity}</div>
                    <div className="text-xs text-zinc-400 mt-1">{lead.reason}</div>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </>
      )}
    </div>
  )
}

export default CorroborateTab
