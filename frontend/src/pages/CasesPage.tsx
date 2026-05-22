import React, { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { FolderOpen, Plus, Search, X } from 'lucide-react'
import toast from 'react-hot-toast'
import { useCases, useCreateCase } from '../api/queries'
import { Card, CardBody } from '../design-system/Card'
import { Button } from '../design-system/Button'
import { TokenBadge } from '../design-system/Badge'
import { Dialog } from '../design-system/Dialog'
import { Skeleton } from '../design-system/Skeleton'
import { EmptyState } from '../design-system/EmptyState'
import { CLASS_COLOR, STATUS_COLOR } from '../design-system/tokens'

export const CasesPage: React.FC = () => {
  const { data, isLoading } = useCases()
  const createMut = useCreateCase()
  const [open, setOpen] = useState(false)
  const [q, setQ] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('all')
  const [form, setForm] = useState({ title: '', description: '', classification: 'confidential', tags: '' })
  const navigate = useNavigate()

  const filtered = useMemo(() => {
    return (data ?? []).filter(c => {
      if (statusFilter !== 'all' && c.status !== statusFilter) return false
      if (q && !c.title.toLowerCase().includes(q.toLowerCase())) return false
      return true
    })
  }, [data, q, statusFilter])

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      const tags = form.tags.split(',').map(t => t.trim()).filter(Boolean)
      const c = await createMut.mutateAsync({ ...form, tags })
      setOpen(false)
      setForm({ title: '', description: '', classification: 'confidential', tags: '' })
      toast.success('Case created')
      navigate(`/cases/${c.id}`)
    } catch { toast.error('Failed to create case') }
  }

  return (
    <div className="p-6 space-y-5 max-w-[1400px] mx-auto">
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-2xl font-bold text-zinc-100 flex items-center gap-2 tracking-tight">
            <FolderOpen size={22} className="text-brand-300" aria-hidden />
            Investigation Cases
          </h1>
          <p className="text-sm text-zinc-400 mt-0.5">
            {data ? `${data.filter(c => c.status === 'active').length} active · ${data.length} total` : '—'}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="relative">
            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-500" aria-hidden />
            <input
              value={q}
              onChange={e => setQ(e.target.value)}
              placeholder="Search cases…"
              className="pl-9 pr-3 py-2 bg-surface-100 border border-surface-300 rounded-lg text-sm text-zinc-100 placeholder-zinc-500 focus:outline-none focus:ring-2 focus:ring-brand-500 w-64"
            />
            {q && <button onClick={() => setQ('')} className="absolute right-2 top-1/2 -translate-y-1/2 text-zinc-500 hover:text-zinc-300" aria-label="Clear search"><X size={12} /></button>}
          </div>
          <select
            value={statusFilter}
            onChange={e => setStatusFilter(e.target.value)}
            className="px-3 py-2 bg-surface-100 border border-surface-300 rounded-lg text-sm text-zinc-100 focus:outline-none focus:ring-2 focus:ring-brand-500"
          >
            <option value="all">All status</option>
            {['active', 'suspended', 'closed', 'archived'].map(s => <option key={s} value={s}>{s}</option>)}
          </select>
          <Button icon={<Plus size={14} />} onClick={() => setOpen(true)}>New Case</Button>
        </div>
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {[0, 1, 2, 3, 4, 5].map(i => <Skeleton key={i} className="h-32 w-full" />)}
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={FolderOpen}
          title="No cases match"
          description="Open a new investigation or relax your filters."
          action={<Button icon={<Plus size={14} />} onClick={() => setOpen(true)}>New Case</Button>}
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {filtered.map(c => (
            <Card
              key={c.id}
              hover
              onClick={() => navigate(`/cases/${c.id}`)}
              role="button"
              tabIndex={0}
              onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); navigate(`/cases/${c.id}`) } }}
            >
              <CardBody className="pt-5">
                <div className="flex items-center gap-2 mb-3 flex-wrap">
                  <TokenBadge value={c.status} classMap={STATUS_COLOR} />
                  <TokenBadge value={c.classification} classMap={CLASS_COLOR} />
                </div>
                <h3 className="text-base font-semibold text-zinc-100 leading-snug line-clamp-2 mb-2">{c.title}</h3>
                {c.description && <p className="text-xs text-zinc-400 line-clamp-2">{c.description}</p>}
                <div className="flex items-center justify-between text-2xs text-zinc-500 mt-4">
                  <span>{c.tags?.slice(0, 2).map(t => <span key={t} className="mr-1 text-brand-300">#{t}</span>)}</span>
                  <span>{new Date(c.created_at).toLocaleDateString()}</span>
                </div>
              </CardBody>
            </Card>
          ))}
        </div>
      )}

      <Dialog open={open} onClose={() => setOpen(false)} title="Open New Investigation" description="Cases inherit your account's classification level by default." size="md">
        <form onSubmit={submit} className="space-y-4">
          <div>
            <label htmlFor="t" className="block text-2xs font-semibold uppercase tracking-wider text-zinc-400 mb-1.5">Title</label>
            <input id="t" value={form.title} onChange={e => setForm(f => ({ ...f, title: e.target.value }))} required
              className="w-full px-3 py-2 bg-surface-50 border border-surface-300 rounded-lg text-sm text-zinc-100 focus:outline-none focus:ring-2 focus:ring-brand-500" />
          </div>
          <div>
            <label htmlFor="d" className="block text-2xs font-semibold uppercase tracking-wider text-zinc-400 mb-1.5">Description</label>
            <textarea id="d" rows={3} value={form.description} onChange={e => setForm(f => ({ ...f, description: e.target.value }))}
              className="w-full px-3 py-2 bg-surface-50 border border-surface-300 rounded-lg text-sm text-zinc-100 focus:outline-none focus:ring-2 focus:ring-brand-500" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="c" className="block text-2xs font-semibold uppercase tracking-wider text-zinc-400 mb-1.5">Classification</label>
              <select id="c" value={form.classification} onChange={e => setForm(f => ({ ...f, classification: e.target.value }))}
                className="w-full px-3 py-2 bg-surface-50 border border-surface-300 rounded-lg text-sm text-zinc-100 focus:outline-none focus:ring-2 focus:ring-brand-500">
                {['public', 'restricted', 'confidential', 'top_secret'].map(c => <option key={c} value={c}>{c.replace('_', ' ')}</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="tg" className="block text-2xs font-semibold uppercase tracking-wider text-zinc-400 mb-1.5">Tags</label>
              <input id="tg" value={form.tags} onChange={e => setForm(f => ({ ...f, tags: e.target.value }))} placeholder="corruption, 2026"
                className="w-full px-3 py-2 bg-surface-50 border border-surface-300 rounded-lg text-sm text-zinc-100 focus:outline-none focus:ring-2 focus:ring-brand-500" />
            </div>
          </div>
          <div className="flex gap-2 pt-2">
            <Button variant="secondary" type="button" onClick={() => setOpen(false)} className="flex-1">Cancel</Button>
            <Button type="submit" loading={createMut.isPending} className="flex-1">Create</Button>
          </div>
        </form>
      </Dialog>
    </div>
  )
}

export default CasesPage
