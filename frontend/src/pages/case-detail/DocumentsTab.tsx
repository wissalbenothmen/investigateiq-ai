import React from 'react'
import { useParams } from 'react-router-dom'
import { FileText, Sparkles, Upload } from 'lucide-react'
import toast from 'react-hot-toast'
import { useDocuments } from '../../api/queries'
import { TokenBadge } from '../../design-system/Badge'
import { TLP_COLOR } from '../../design-system/tokens'
import { Skeleton } from '../../design-system/Skeleton'
import { EmptyState } from '../../design-system/EmptyState'
import { Button } from '../../design-system/Button'
import api from '../../api/client'

export const DocumentsTab: React.FC = () => {
  const { caseId = '' } = useParams<{ caseId: string }>()
  const { data, isLoading, refetch } = useDocuments(caseId)
  const inputRef = React.useRef<HTMLInputElement>(null)
  const [uploading, setUploading] = React.useState(false)

  const onUpload = async (file: File) => {
    setUploading(true)
    try {
      const fd = new FormData()
      fd.append('file', file)
      await api.post(`/documents/upload?case_id=${caseId}`, fd)
      toast.success(`${file.name} stored`)
      refetch()
    } catch (e) {
      toast.error('Upload failed')
    } finally { setUploading(false) }
  }

  const extract = async (docId: string) => {
    try {
      await api.post(`/documents/${docId}/extract-entities`)
      toast.success('Entity extraction queued')
      setTimeout(() => refetch(), 1500)
    } catch { toast.error('Extraction failed (OCR text required first)') }
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="text-sm text-zinc-400">{(data?.length ?? 0)} document(s) on file</p>
        <input
          ref={inputRef}
          type="file"
          className="hidden"
          accept="application/pdf,image/*,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain"
          onChange={e => e.target.files?.[0] && onUpload(e.target.files[0])}
        />
        <Button icon={<Upload size={14} />} loading={uploading} onClick={() => inputRef.current?.click()}>
          Upload Document
        </Button>
      </div>

      {isLoading ? (
        <div className="space-y-2">{[0, 1, 2, 3].map(i => <Skeleton key={i} className="h-16 w-full" />)}</div>
      ) : (data?.length ?? 0) === 0 ? (
        <EmptyState
          icon={FileText}
          title="No documents uploaded"
          description="Drop PDFs, images, or DOCX. Once OCR text is attached we'll extract entities, dates, and amounts with GPT-4.1-mini."
          action={<Button icon={<Upload size={14} />} onClick={() => inputRef.current?.click()}>Upload first document</Button>}
        />
      ) : (
        <ul className="space-y-2">
          {(data ?? []).map(d => (
            <li key={d.id} className="iiq-card p-4 flex items-center gap-3">
              <div className="shrink-0 w-9 h-9 rounded-lg bg-brand-500/15 border border-brand-500/30 flex items-center justify-center">
                <FileText size={16} className="text-brand-300" aria-hidden />
              </div>
              <div className="min-w-0 flex-1">
                <div className="text-sm font-medium text-zinc-100 truncate">{d.filename}</div>
                <div className="text-2xs text-zinc-500 mt-0.5 flex gap-2 flex-wrap">
                  <span>{(d.file_size_bytes / 1024).toFixed(0)} KB</span>
                  <span>·</span>
                  <span>{d.page_count} pages</span>
                  <span>·</span>
                  <span className="font-mono">{d.doc_type}</span>
                  <span>·</span>
                  <span>{d.ingestion_status}</span>
                  {Object.values(d.entities_extracted ?? {}).flat().length > 0 && (
                    <span className="text-brand-300 ml-2 flex items-center gap-1">
                      <Sparkles size={10} aria-hidden /> {Object.values(d.entities_extracted ?? {}).flat().length} extracted
                    </span>
                  )}
                </div>
              </div>
              <TokenBadge value={d.tlp_classification} classMap={TLP_COLOR} />
              <Button size="sm" variant="ghost" icon={<Sparkles size={12} />} onClick={() => extract(d.id)}>
                Extract
              </Button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default DocumentsTab
