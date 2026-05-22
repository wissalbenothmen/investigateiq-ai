import React from 'react'
import { LucideIcon } from 'lucide-react'
import { cn } from '../lib/cn'

interface EmptyStateProps {
  icon: LucideIcon
  title: string
  description: string
  action?: React.ReactNode
  className?: string
}

export const EmptyState: React.FC<EmptyStateProps> = ({ icon: Icon, title, description, action, className }) => (
  <div className={cn(
    'iiq-card iiq-grid-bg flex flex-col items-center justify-center py-16 px-6 text-center relative overflow-hidden',
    className,
  )}>
    <div className="absolute -inset-1 bg-gradient-aurora opacity-50 pointer-events-none" aria-hidden />
    <div className="relative w-14 h-14 rounded-2xl bg-brand-500/10 border border-brand-500/30 flex items-center justify-center mb-4 shadow-glow">
      <Icon size={26} className="text-brand-300" aria-hidden />
    </div>
    <h3 className="relative text-lg font-semibold text-zinc-100 mb-1">{title}</h3>
    <p className="relative text-sm text-zinc-400 max-w-sm mb-4">{description}</p>
    {action && <div className="relative">{action}</div>}
  </div>
)
