import React from 'react'
import { cn } from '../lib/cn'

interface StatProps {
  label: string
  value: React.ReactNode
  icon?: React.ReactNode
  trend?: { value: number; label?: string }
  accent?: 'brand' | 'success' | 'warning' | 'danger' | 'info' | 'accent'
  className?: string
}

const ACCENT: Record<NonNullable<StatProps['accent']>, string> = {
  brand:   'text-brand-300   from-brand-500/20    to-brand-500/0',
  success: 'text-success-400 from-success-500/20  to-success-500/0',
  warning: 'text-warning-400 from-warning-500/20  to-warning-500/0',
  danger:  'text-danger-400  from-danger-500/20   to-danger-500/0',
  info:    'text-info-400    from-info-500/20     to-info-500/0',
  accent:  'text-accent-400  from-accent-500/20   to-accent-500/0',
}

export const Stat: React.FC<StatProps> = ({ label, value, icon, trend, accent = 'brand', className }) => (
  <div className={cn('iiq-card p-5 relative overflow-hidden group', className)}>
    <div className={cn('absolute -top-12 -right-12 w-40 h-40 rounded-full opacity-60 blur-2xl bg-gradient-to-br', ACCENT[accent])} aria-hidden />
    <div className="relative flex items-start justify-between mb-3">
      <div className="text-xs uppercase tracking-wider text-zinc-400">{label}</div>
      {icon && (
        <div className={cn('w-8 h-8 rounded-lg bg-surface-300/60 border border-surface-400/60 flex items-center justify-center', ACCENT[accent].split(' ')[0])}>
          {icon}
        </div>
      )}
    </div>
    <div className={cn('relative text-3xl font-bold tracking-tight font-mono', ACCENT[accent].split(' ')[0])}>{value}</div>
    {trend && (
      <div className="relative mt-2 text-xs text-zinc-400">
        <span className={trend.value >= 0 ? 'text-success-400' : 'text-danger-400'}>
          {trend.value >= 0 ? '▲' : '▼'} {Math.abs(trend.value)}%
        </span>
        {trend.label && <span className="ml-2 text-zinc-500">{trend.label}</span>}
      </div>
    )}
  </div>
)
