import React from 'react'
import { Link, NavLink, Outlet, useParams } from 'react-router-dom'
import { Activity, ArrowLeft, BarChart3, Clock, FileText, Network, Sparkles, ShieldAlert } from 'lucide-react'
import { useCase, useCaseStats } from '../api/queries'
import { Card } from '../design-system/Card'
import { Stat } from '../design-system/Stat'
import { TokenBadge } from '../design-system/Badge'
import { Skeleton } from '../design-system/Skeleton'
import { CLASS_COLOR, STATUS_COLOR } from '../design-system/tokens'
import { cn } from '../lib/cn'

const TABS = [
  { to: 'overview',  label: 'Overview',  icon: BarChart3 },
  { to: 'entities',  label: 'Entities',  icon: Network },
  { to: 'timeline',  label: 'Timeline',  icon: Clock },
  { to: 'documents', label: 'Documents', icon: FileText },
  { to: 'analytics', label: 'Analytics', icon: Activity },
  { to: 'corroborate', label: 'AI Corroborate', icon: Sparkles },
]

export const CaseDetailPage: React.FC = () => {
  const { caseId = '' } = useParams<{ caseId: string }>()
  const { data: c } = useCase(caseId)
  const { data: stats } = useCaseStats(caseId)

  const formatBytes = (b: number) => b < 1e6 ? `${(b / 1e3).toFixed(0)} KB` : b < 1e9 ? `${(b / 1e6).toFixed(1)} MB` : `${(b / 1e9).toFixed(2)} GB`

  return (
    <div className="p-6 space-y-5 max-w-[1400px] mx-auto">
      <Link to="/cases" className="inline-flex items-center gap-1.5 text-xs text-zinc-400 hover:text-brand-300 transition-colors">
        <ArrowLeft size={12} aria-hidden /> Back to cases
      </Link>

      <div className="iiq-card p-6 relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-aurora opacity-60 pointer-events-none" aria-hidden />
        <div className="relative">
          <div className="flex items-center gap-2 mb-3 flex-wrap">
            {c ? <TokenBadge value={c.status} classMap={STATUS_COLOR} /> : <Skeleton className="h-5 w-16" />}
            {c ? <TokenBadge value={c.classification} classMap={CLASS_COLOR} /> : <Skeleton className="h-5 w-24" />}
            {c?.tags?.map(t => <TokenBadge key={t} value={t} classMap={{}} />)}
          </div>
          {c ? (
            <>
              <h1 className="text-2xl md:text-3xl font-bold text-zinc-100 tracking-tight">{c.title}</h1>
              {c.description && <p className="text-zinc-400 mt-2 max-w-3xl">{c.description}</p>}
            </>
          ) : (
            <>
              <Skeleton className="h-9 w-2/3" />
              <Skeleton className="h-4 w-1/2 mt-2" />
            </>
          )}
        </div>
      </div>

      {/* KPI strip */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        <Stat label="Entities"    value={stats?.entities ?? '–'}        accent="brand"   icon={<Network size={14} />} />
        <Stat label="Documents"   value={stats?.documents ?? '–'}       accent="info"    icon={<FileText size={14} />} />
        <Stat label="Connections" value={stats?.connections ?? '–'}     accent="accent"  icon={<Network size={14} />} />
        <Stat label="Timeline"    value={stats?.timeline_events ?? '–'} accent="warning" icon={<Clock size={14} />} />
        <Stat label="Storage"     value={stats ? formatBytes(stats.storage_used_bytes) : '–'} accent="success" icon={<ShieldAlert size={14} />} />
      </div>

      {/* Tabs */}
      <Card>
        <div className="flex items-center gap-1 px-3 pt-3 border-b border-surface-300/60 overflow-x-auto">
          {TABS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === 'overview'}
              className={({ isActive }) =>
                cn(
                  'inline-flex items-center gap-1.5 px-3 py-2.5 text-sm font-medium border-b-2 -mb-px transition-colors',
                  isActive
                    ? 'border-brand-500 text-brand-300'
                    : 'border-transparent text-zinc-400 hover:text-zinc-200 hover:border-surface-400',
                )
              }
            >
              <Icon size={14} aria-hidden />
              {label}
            </NavLink>
          ))}
        </div>
        <div className="p-5">
          <Outlet />
        </div>
      </Card>
    </div>
  )
}

export default CaseDetailPage
