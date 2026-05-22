import React, { useMemo, useState } from 'react'
import { useParams } from 'react-router-dom'
import { LayoutList, Network, Search } from 'lucide-react'
import { useConnections, useEntities } from '../../api/queries'
import { ENTITY_TYPE_COLOR, ENTITY_TYPE_LABEL, RISK_COLOR } from '../../design-system/tokens'
import { TokenBadge } from '../../design-system/Badge'
import { Skeleton } from '../../design-system/Skeleton'
import { EmptyState } from '../../design-system/EmptyState'
import { EntityGraph } from '../../design-system/EntityGraph'
import { cn } from '../../lib/cn'

type GraphPayload = {
  nodes?: { id: string; label: string; type: any; risk_level: any }[]
  edges?: { id: string; source: string; target: string; label: string; confidence: number }[]
}

export const EntitiesTab: React.FC = () => {
  const { caseId = '' } = useParams<{ caseId: string }>()
  const { data: entities, isLoading } = useEntities(caseId)
  const { data: graph } = useConnections(caseId)
  const [q, setQ] = useState('')
  const [typeFilter, setTypeFilter] = useState<string>('all')
  const [view, setView] = useState<'graph' | 'list'>('graph')

  const filtered = useMemo(() => {
    return (entities ?? []).filter(e => {
      if (typeFilter !== 'all' && e.entity_type !== typeFilter) return false
      if (q && !e.canonical_name.toLowerCase().includes(q.toLowerCase())) return false
      return true
    })
  }, [entities, q, typeFilter])

  const graphNodes = useMemo(() => {
    const g = graph as GraphPayload | undefined
    if (!g?.nodes) return (entities ?? []).map(e => ({
      id: e.id, label: e.canonical_name, type: e.entity_type, risk_level: e.risk_level, mention_count: e.mention_count,
    }))
    const counts = new Map((entities ?? []).map(e => [e.id, e.mention_count]))
    return g.nodes.map(n => ({ ...n, mention_count: counts.get(n.id) ?? 0 }))
  }, [graph, entities])

  const graphEdges = useMemo(() => {
    const g = graph as GraphPayload | undefined
    return g?.edges ?? []
  }, [graph])

  if (isLoading) return (
    <div className="space-y-2">{[0, 1, 2, 3, 4].map(i => <Skeleton key={i} className="h-14 w-full" />)}</div>
  )

  if ((entities?.length ?? 0) === 0) {
    return (
      <EmptyState
        icon={Search}
        title="No entities yet"
        description="Upload a document and run AI entity extraction to populate the knowledge graph."
      />
    )
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col md:flex-row gap-2 md:items-center">
        <div className="relative flex-1">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-500" aria-hidden />
          <input
            value={q}
            onChange={e => setQ(e.target.value)}
            placeholder="Search entities…"
            className="w-full pl-9 pr-3 py-2 bg-surface-50/80 border border-surface-400/60 rounded-lg text-sm text-zinc-100 placeholder-zinc-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
        <select
          value={typeFilter}
          onChange={e => setTypeFilter(e.target.value)}
          className="px-3 py-2 bg-surface-50/80 border border-surface-400/60 rounded-lg text-sm text-zinc-100 focus:outline-none focus:ring-2 focus:ring-brand-500"
        >
          <option value="all">All types</option>
          {Object.entries(ENTITY_TYPE_LABEL).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
        <div className="flex bg-surface-100 border border-surface-300 rounded-lg p-1 ml-auto">
          <button
            onClick={() => setView('graph')}
            aria-pressed={view === 'graph'}
            className={cn(
              'flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-colors',
              view === 'graph' ? 'bg-brand-500/20 text-brand-200' : 'text-zinc-400 hover:text-zinc-200',
            )}
          >
            <Network size={12} aria-hidden /> Graph
          </button>
          <button
            onClick={() => setView('list')}
            aria-pressed={view === 'list'}
            className={cn(
              'flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-colors',
              view === 'list' ? 'bg-brand-500/20 text-brand-200' : 'text-zinc-400 hover:text-zinc-200',
            )}
          >
            <LayoutList size={12} aria-hidden /> List
          </button>
        </div>
      </div>

      {view === 'graph' ? (
        <EntityGraph
          nodes={graphNodes}
          edges={graphEdges}
          height={560}
        />
      ) : (
        <ul className="space-y-2">
          {filtered.map(e => {
            const tk = ENTITY_TYPE_COLOR[e.entity_type] ?? ENTITY_TYPE_COLOR.person
            return (
              <li key={e.id} className={`flex items-center gap-3 p-3 rounded-lg ${tk.bg} ${tk.border} border hover:shadow-glow transition-shadow`}>
                <span className={`iiq-dot ${tk.dot}`} aria-hidden />
                <div className="min-w-0 flex-1">
                  <div className="text-sm font-medium text-zinc-100 truncate">{e.canonical_name}</div>
                  <div className="text-2xs text-zinc-500">{ENTITY_TYPE_LABEL[e.entity_type] ?? e.entity_type} · {e.mention_count} mentions</div>
                </div>
                <TokenBadge value={e.risk_level} classMap={RISK_COLOR} />
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}

export default EntitiesTab
