import React from 'react'
import { useParams } from 'react-router-dom'
import { useDocuments, useEntities, useTimeline } from '../../api/queries'
import { TokenBadge } from '../../design-system/Badge'
import { SIG_COLOR, ENTITY_TYPE_COLOR } from '../../design-system/tokens'
import { Skeleton } from '../../design-system/Skeleton'

export const OverviewTab: React.FC = () => {
  const { caseId = '' } = useParams<{ caseId: string }>()
  const ents = useEntities(caseId)
  const docs = useDocuments(caseId)
  const tl = useTimeline(caseId)

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
      {/* Recent timeline */}
      <div className="lg:col-span-2">
        <h3 className="text-sm font-semibold text-zinc-200 mb-3">Recent Timeline</h3>
        {tl.isLoading ? (
          <div className="space-y-2">{[0, 1, 2, 3, 4].map(i => <Skeleton key={i} className="h-12 w-full" />)}</div>
        ) : (
          <ol className="space-y-2.5 border-l-2 border-surface-300/50 pl-4">
            {(tl.data ?? []).slice(0, 8).map(ev => (
              <li key={ev.id} className="relative">
                <span className="absolute -left-[1.42rem] top-1.5 iiq-dot bg-brand-400 ring-4 ring-surface-100" />
                <div className="flex items-center gap-2 mb-0.5">
                  <span className="text-2xs font-mono text-zinc-500">{ev.event_date}</span>
                  <TokenBadge value={ev.significance} classMap={SIG_COLOR} />
                </div>
                <div className="text-sm text-zinc-200">{ev.description}</div>
              </li>
            ))}
            {(tl.data?.length ?? 0) === 0 && <li className="text-sm text-zinc-500">No timeline events yet.</li>}
          </ol>
        )}
      </div>

      {/* Top entities + recent docs */}
      <div className="space-y-5">
        <div>
          <h3 className="text-sm font-semibold text-zinc-200 mb-3">High-Risk Entities</h3>
          {ents.isLoading ? (
            <div className="space-y-2">{[0, 1, 2, 3].map(i => <Skeleton key={i} className="h-10 w-full" />)}</div>
          ) : (
            <ul className="space-y-2">
              {(ents.data ?? [])
                .filter(e => e.risk_level === 'critical' || e.risk_level === 'high')
                .slice(0, 6)
                .map(e => {
                  const tk = ENTITY_TYPE_COLOR[e.entity_type] ?? ENTITY_TYPE_COLOR.person
                  return (
                    <li key={e.id} className={`flex items-center gap-2 p-2 rounded-lg ${tk.bg} ${tk.border} border`}>
                      <span className={`iiq-dot ${tk.dot}`} aria-hidden />
                      <span className="text-sm text-zinc-100 truncate flex-1">{e.canonical_name}</span>
                      <span className="text-2xs font-mono text-zinc-500">{e.mention_count}×</span>
                    </li>
                  )
                })}
              {(ents.data ?? []).filter(e => e.risk_level === 'critical' || e.risk_level === 'high').length === 0 && (
                <li className="text-sm text-zinc-500">No high-risk entities flagged.</li>
              )}
            </ul>
          )}
        </div>

        <div>
          <h3 className="text-sm font-semibold text-zinc-200 mb-3">Latest Evidence</h3>
          {docs.isLoading ? (
            <div className="space-y-2">{[0, 1, 2].map(i => <Skeleton key={i} className="h-10 w-full" />)}</div>
          ) : (
            <ul className="space-y-2">
              {(docs.data ?? []).slice(0, 5).map(d => (
                <li key={d.id} className="flex items-center gap-2 p-2 rounded-lg bg-surface-50/60 border border-surface-300/50">
                  <span className="text-sm text-zinc-200 truncate flex-1">{d.filename}</span>
                  <span className="text-2xs font-mono text-zinc-500 uppercase">{d.tlp_classification}</span>
                </li>
              ))}
              {(docs.data?.length ?? 0) === 0 && <li className="text-sm text-zinc-500">No documents yet.</li>}
            </ul>
          )}
        </div>
      </div>
    </div>
  )
}

export default OverviewTab
