import React, { useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ActivityIcon, AlertTriangle, Brain, Clock, Database, FileText,
  FolderOpen, Network, Sparkles, TrendingUp, Users, Zap,
} from 'lucide-react'
import { useCases } from '../api/queries'
import { Card, CardBody, CardHeader } from '../design-system/Card'
import { Stat } from '../design-system/Stat'
import { TokenBadge } from '../design-system/Badge'
import { SkeletonCard } from '../design-system/Skeleton'
import { CLASS_COLOR, SIG_COLOR, STATUS_COLOR } from '../design-system/tokens'
import { Button } from '../design-system/Button'

const AI_ACTIVITY = [
  { time: '2m ago',  text: 'GPT-4.1-mini extracted 14 entities from FOIA-Response-Q1-2026.pdf', icon: Brain,      tint: 'text-brand-300' },
  { time: '11m ago', text: 'Whisper-Large-v3 transcribed source interview · 4 speakers',         icon: Sparkles,  tint: 'text-accent-400' },
  { time: '23m ago', text: 'Detected 2 timeline gaps in Pharma Trial Data Manipulation',         icon: AlertTriangle, tint: 'text-warning-400' },
  { time: '41m ago', text: 'Contradiction detector flagged inconsistent dates in Council vote',  icon: AlertTriangle, tint: 'text-danger-400' },
  { time: '1h ago',  text: 'Cross-document corroboration produced 6 new story leads',            icon: Zap,       tint: 'text-success-400' },
]

const TOP_LEADS = [
  { case_title: 'Sunset Holdings Procurement Fraud', severity: 'critical', reason: '$2.4M wire to Geneva PBC; matches PEP hit' },
  { case_title: 'Offshore Shell Company Network',    severity: 'critical', reason: 'Kontora Geneva SA failed sanctions screening' },
  { case_title: 'Pharma Trial Data Manipulation',    severity: 'high',     reason: '19 adverse events omitted from NDA submission' },
  { case_title: 'Defense Contractor Bribery Probe',  severity: 'high',     reason: 'DOD contract awarded 11 days after honoraria' },
]

export const DashboardPage: React.FC = () => {
  const { data: cases, isLoading } = useCases()
  const navigate = useNavigate()

  const stats = useMemo(() => {
    if (!cases) return null
    return {
      total: cases.length,
      active: cases.filter(c => c.status === 'active').length,
      sensitive: cases.filter(c => c.classification === 'top_secret' || c.classification === 'confidential').length,
      storage: cases.reduce((acc, c) => acc + (c.storage_used_bytes || 0), 0),
    }
  }, [cases])

  const formatBytes = (b: number) => b < 1e6 ? `${(b / 1e3).toFixed(0)} KB` : b < 1e9 ? `${(b / 1e6).toFixed(1)} MB` : `${(b / 1e9).toFixed(2)} GB`

  return (
    <div className="p-6 space-y-6 max-w-[1400px] mx-auto">
      {/* Hero */}
      <div className="relative iiq-card overflow-hidden p-8">
        <div className="absolute inset-0 bg-gradient-aurora opacity-70" aria-hidden />
        <div className="absolute -top-20 -right-20 w-72 h-72 bg-brand-600/25 blur-3xl rounded-full pointer-events-none animate-pulse-slow" aria-hidden />
        <div className="relative flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-2 text-2xs uppercase tracking-wider text-brand-300">
              <Sparkles size={12} aria-hidden /> Live · AI augmented · Audit grade
            </div>
            <h1 className="text-3xl md:text-4xl font-bold iiq-gradient-text tracking-tight">Investigations Command Center</h1>
            <p className="text-zinc-400 mt-2 max-w-2xl">
              Turn evidence into insight. Cross-document corroboration, voice transcription, entity link analysis and story-lead reporting — all wired to an immutable audit trail.
            </p>
          </div>
          <Button size="lg" icon={<FolderOpen size={16} />} onClick={() => navigate('/cases')}>Browse Cases</Button>
        </div>
      </div>

      {/* KPIs */}
      {isLoading ? (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <SkeletonCard /><SkeletonCard /><SkeletonCard /><SkeletonCard />
        </div>
      ) : (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <Stat label="Active Cases"        value={stats?.active ?? 0}                accent="brand"   icon={<FolderOpen size={14} />} trend={{ value: 18, label: 'vs. last quarter' }} />
          <Stat label="Sensitive (Conf+)"   value={stats?.sensitive ?? 0}             accent="warning" icon={<AlertTriangle size={14} />} />
          <Stat label="Evidence on File"    value={formatBytes(stats?.storage ?? 0)}  accent="info"    icon={<Database size={14} />} trend={{ value: 12, label: 'this month' }} />
          <Stat label="AI Extractions Today" value={'412'}                            accent="accent"  icon={<Brain size={14} />} trend={{ value: 34 }} />
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Recent activity */}
        <Card className="lg:col-span-2">
          <CardHeader>
            <div>
              <h2 className="text-base font-semibold text-zinc-100 flex items-center gap-2">
                <ActivityIcon size={16} className="text-brand-300" aria-hidden /> Live AI Activity
              </h2>
              <p className="text-xs text-zinc-500 mt-0.5">Streaming model invocations, OCR pipeline, and gap detection.</p>
            </div>
            <span className="iiq-shimmer rounded-md px-2 py-1 text-2xs uppercase tracking-wider text-brand-100 border border-brand-500/30">
              live
            </span>
          </CardHeader>
          <CardBody>
            <ul className="space-y-3">
              {AI_ACTIVITY.map((a, i) => {
                const Icon = a.icon
                return (
                  <li key={i} className="flex items-start gap-3 p-3 rounded-lg bg-surface-50/60 border border-surface-300/50 hover:border-brand-500/40 transition-colors">
                    <div className={`shrink-0 w-8 h-8 rounded-lg bg-surface-300/70 border border-surface-400/60 flex items-center justify-center ${a.tint}`}>
                      <Icon size={14} aria-hidden />
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="text-sm text-zinc-200">{a.text}</div>
                      <div className="text-2xs text-zinc-500 mt-0.5">{a.time}</div>
                    </div>
                  </li>
                )
              })}
            </ul>
          </CardBody>
        </Card>

        {/* AI-surfaced story leads */}
        <Card>
          <CardHeader>
            <h2 className="text-base font-semibold text-zinc-100 flex items-center gap-2">
              <Zap size={16} className="text-warning-400" aria-hidden /> Top Story Leads
            </h2>
          </CardHeader>
          <CardBody>
            <ul className="space-y-3">
              {TOP_LEADS.map((lead, i) => (
                <li key={i} className="p-3 rounded-lg bg-surface-50/60 border border-surface-300/50">
                  <div className="flex items-center gap-2 mb-1">
                    <TokenBadge value={lead.severity} classMap={SIG_COLOR} />
                  </div>
                  <div className="text-sm font-medium text-zinc-200">{lead.case_title}</div>
                  <div className="text-xs text-zinc-400 mt-1">{lead.reason}</div>
                </li>
              ))}
            </ul>
          </CardBody>
        </Card>

        {/* Cases preview */}
        <Card className="lg:col-span-3">
          <CardHeader>
            <h2 className="text-base font-semibold text-zinc-100 flex items-center gap-2">
              <Network size={16} className="text-accent-400" aria-hidden /> Active Investigations
            </h2>
            <button
              onClick={() => navigate('/cases')}
              className="text-xs text-brand-300 hover:text-brand-200 transition-colors"
            >View all →</button>
          </CardHeader>
          <CardBody>
            {isLoading ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                <SkeletonCard /><SkeletonCard /><SkeletonCard />
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                {(cases ?? []).slice(0, 6).map(c => (
                  <button
                    key={c.id}
                    onClick={() => navigate(`/cases/${c.id}`)}
                    className="iiq-card iiq-card-hover text-left p-4 group"
                  >
                    <div className="flex items-center gap-2 mb-2 flex-wrap">
                      <TokenBadge value={c.status} classMap={STATUS_COLOR} />
                      <TokenBadge value={c.classification} classMap={CLASS_COLOR} />
                    </div>
                    <div className="text-sm font-semibold text-zinc-100 leading-snug line-clamp-2">{c.title}</div>
                    <div className="flex items-center gap-3 mt-3 text-2xs text-zinc-500">
                      <span className="flex items-center gap-1"><FileText size={11} aria-hidden /> docs</span>
                      <span className="flex items-center gap-1"><Users size={11} aria-hidden /> entities</span>
                      <span className="flex items-center gap-1"><Clock size={11} aria-hidden /> timeline</span>
                      <span className="ml-auto group-hover:text-brand-300 transition-colors">
                        Open <TrendingUp size={11} aria-hidden className="inline" />
                      </span>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </CardBody>
        </Card>
      </div>
    </div>
  )
}

export default DashboardPage
