import React, { useMemo, useState } from 'react'
import { useParams } from 'react-router-dom'
import { CalendarClock } from 'lucide-react'
import { useTimeline } from '../../api/queries'
import { TokenBadge } from '../../design-system/Badge'
import { SIG_COLOR } from '../../design-system/tokens'
import { Skeleton } from '../../design-system/Skeleton'
import { EmptyState } from '../../design-system/EmptyState'

const SIG_DOT: Record<string, string> = {
  low: 'bg-zinc-500', medium: 'bg-info-400', high: 'bg-warning-400', critical: 'bg-danger-400',
}

export const TimelineTab: React.FC = () => {
  const { caseId = '' } = useParams<{ caseId: string }>()
  const { data, isLoading } = useTimeline(caseId)
  const [sig, setSig] = useState<string>('all')

  const events = useMemo(() => {
    const list = data ?? []
    const filtered = sig === 'all' ? list : list.filter(e => e.significance === sig)
    return [...filtered].sort((a, b) => a.event_date.localeCompare(b.event_date))
  }, [data, sig])

  if (isLoading) return <div className="space-y-2">{[0, 1, 2, 3, 4, 5].map(i => <Skeleton key={i} className="h-16 w-full" />)}</div>
  if ((data?.length ?? 0) === 0) {
    return <EmptyState icon={CalendarClock} title="No timeline events" description="Add events manually or let AI extract dated events from documents." />
  }

  return (
    <div className="space-y-4">
      <div className="flex gap-2">
        {['all', 'low', 'medium', 'high', 'critical'].map(s => (
          <button
            key={s}
            onClick={() => setSig(s)}
            className={`px-2.5 py-1 rounded-md text-xs font-medium capitalize transition-colors ${
              sig === s
                ? 'bg-brand-500/20 text-brand-200 border border-brand-500/40'
                : 'bg-surface-300/60 text-zinc-400 border border-surface-400/60 hover:bg-surface-400/60'
            }`}
          >{s}</button>
        ))}
      </div>

      <ol className="relative border-l-2 border-surface-300/60 pl-6 space-y-4">
        {events.map(ev => (
          <li key={ev.id} className="relative">
            <span className={`absolute -left-[1.95rem] top-2 w-3 h-3 rounded-full ${SIG_DOT[ev.significance] ?? 'bg-zinc-500'} ring-4 ring-surface-100`} />
            <div className="iiq-card p-4">
              <div className="flex items-center gap-2 mb-1">
                <span className="font-mono text-xs text-zinc-500">{ev.event_date}</span>
                <TokenBadge value={ev.significance} classMap={SIG_COLOR} />
              </div>
              <div className="text-sm text-zinc-100">{ev.description}</div>
            </div>
          </li>
        ))}
      </ol>
    </div>
  )
}

export default TimelineTab
