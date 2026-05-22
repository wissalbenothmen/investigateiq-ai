import React, { useEffect, useRef } from 'react'
import { X } from 'lucide-react'
import { cn } from '../lib/cn'
import { Button } from './Button'

interface DialogProps {
  open: boolean
  onClose: () => void
  title?: React.ReactNode
  description?: React.ReactNode
  children: React.ReactNode
  className?: string
  /** Maximum width: 'sm' | 'md' | 'lg' | 'xl' */
  size?: 'sm' | 'md' | 'lg' | 'xl' | '2xl'
}

const WIDTHS = { sm: 'max-w-md', md: 'max-w-lg', lg: 'max-w-2xl', xl: 'max-w-3xl', '2xl': 'max-w-5xl' } as const

export const Dialog: React.FC<DialogProps> = ({ open, onClose, title, description, children, className, size = 'md' }) => {
  const ref = useRef<HTMLDivElement>(null)
  const previousActive = useRef<HTMLElement | null>(null)

  useEffect(() => {
    if (!open) return
    previousActive.current = document.activeElement as HTMLElement | null
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
      if (e.key === 'Tab' && ref.current) {
        const focusables = ref.current.querySelectorAll<HTMLElement>(
          'a, button, input, textarea, select, [tabindex]:not([tabindex="-1"])',
        )
        if (focusables.length === 0) return
        const first = focusables[0]
        const last = focusables[focusables.length - 1]
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus() }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus() }
      }
    }
    document.addEventListener('keydown', onKey)
    document.body.style.overflow = 'hidden'
    // Focus first focusable inside dialog
    queueMicrotask(() => {
      const first = ref.current?.querySelector<HTMLElement>(
        'a, button, input, textarea, select, [tabindex]:not([tabindex="-1"])',
      )
      first?.focus()
    })
    return () => {
      document.removeEventListener('keydown', onKey)
      document.body.style.overflow = ''
      previousActive.current?.focus()
    }
  }, [open, onClose])

  if (!open) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 animate-fade-in"
      role="presentation"
      onClick={onClose}
    >
      <div className="absolute inset-0 bg-surface-0/80 backdrop-blur-sm" aria-hidden />
      <div
        ref={ref}
        role="dialog"
        aria-modal="true"
        aria-labelledby={title ? 'dlg-title' : undefined}
        aria-describedby={description ? 'dlg-desc' : undefined}
        onClick={e => e.stopPropagation()}
        className={cn(
          'relative iiq-card w-full animate-slide-up shadow-elevated',
          WIDTHS[size],
          className,
        )}
      >
        {title && (
          <div className="flex items-start justify-between gap-4 p-5 pb-3 border-b border-surface-300/60">
            <div className="min-w-0">
              {title && <h2 id="dlg-title" className="text-lg font-semibold text-zinc-50">{title}</h2>}
              {description && <p id="dlg-desc" className="text-sm text-zinc-400 mt-1">{description}</p>}
            </div>
            <Button variant="ghost" size="sm" onClick={onClose} aria-label="Close dialog" icon={<X size={14} />} />
          </div>
        )}
        <div className="p-5 pt-4 max-h-[70vh] overflow-y-auto">{children}</div>
      </div>
    </div>
  )
}
