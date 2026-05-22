/* Shared types — single source of truth. Avoid redeclaring per-page. */

export type CaseStatus = 'active' | 'suspended' | 'closed' | 'archived'
export type Classification = 'public' | 'restricted' | 'confidential' | 'top_secret'
export type Significance = 'low' | 'medium' | 'high' | 'critical'
export type RiskLevel = 'unknown' | 'low' | 'medium' | 'high' | 'critical'
export type TlpClassification = 'white' | 'green' | 'amber' | 'red'
export type EntityType = 'person' | 'organization' | 'location' | 'asset' | 'event'
export type DocType = 'court_filing' | 'financial_record' | 'correspondence' | 'leaked_doc' | 'public_record' | 'interview_transcript'

export interface User {
  id: string
  email: string
  full_name: string
  role: 'admin' | 'editor' | 'analyst' | 'investigator' | 'journalist'
  is_active: boolean
}

export interface Case {
  id: string
  title: string
  description: string | null
  status: CaseStatus
  classification: Classification
  lead_investigator_id: string | null
  tags: string[]
  storage_quota_bytes: number
  storage_used_bytes: number
  created_at: string
  updated_at: string
}

export interface CaseStats {
  case_id: string
  entities: number
  documents: number
  connections: number
  timeline_events: number
  sources: number
  storage_used_bytes: number
}

export interface Entity {
  id: string
  case_id: string
  canonical_name: string
  entity_type: EntityType
  risk_level: RiskLevel
  mention_count: number
  created_at: string
  updated_at: string
}

export interface EntityConnection {
  id: string
  case_id: string
  from_entity_id: string
  to_entity_id: string
  connection_type: string
  confidence: number
  evidence_docs: string[]
  created_at: string
}

export interface ExtractedEntities {
  persons?: string[]
  organizations?: string[]
  dates?: string[]
  locations?: string[]
  amounts?: string[]
  legal_references?: string[]
  [key: string]: unknown
}

export interface InvestigativeDocument {
  id: string
  case_id: string
  filename: string
  content_type: string
  doc_type: DocType
  file_size_bytes: number
  page_count: number
  language_detected: string
  source_credibility_score: number
  tlp_classification: TlpClassification
  ingestion_status: 'queued' | 'stored' | 'extracting' | 'extracted' | 'failed'
  entities_extracted: ExtractedEntities
  created_at: string
}

export interface TimelineEvent {
  id: string
  case_id: string
  event_date: string
  description: string
  significance: Significance
  entity_ids: string[]
  document_ids: string[]
  created_at: string
}

export interface DiarizedSegment {
  speaker: string
  text: string
  order?: number
  ts_start?: number
  ts_end?: number
}

export interface VoiceRecord {
  id: string
  case_id: string
  voice_transcript: string
  transcript_status: string
  provider: string | null
  model?: string | null
  diarized_segments: DiarizedSegment[]
  speaker_count: number
  protection_level: string
  is_redacted: boolean
  voice_file_url: string | null
  created_at: string | null
}

export interface CorroborationResult {
  status: 'completed' | 'no_transcript' | 'no_interview'
  mode?: string
  case_id: string
  transcript_excerpt?: string
  documents_checked?: number
  entities?: Record<string, string[]>
  corroborations?: Array<{ entity: string; doc_filename: string; snippet: string }>
  uncorroborated?: Array<{ entity: string; entity_type: string }>
  story_leads?: Array<{ entity: string; reason: string; severity?: string }>
}
