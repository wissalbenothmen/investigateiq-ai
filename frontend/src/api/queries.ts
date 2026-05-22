import { useQuery, useMutation, useQueryClient, type UseQueryResult } from '@tanstack/react-query'
import api from './client'
import type {
  Case, CaseStats, Entity, EntityConnection, InvestigativeDocument, TimelineEvent, VoiceRecord,
} from '../types'

/** Query keys. Prefer arrays so partial invalidation works. */
export const keys = {
  cases: ['cases'] as const,
  case: (id: string) => ['cases', id] as const,
  caseStats: (id: string) => ['cases', id, 'stats'] as const,
  entities: (caseId: string) => ['entities', 'case', caseId] as const,
  connections: (caseId: string) => ['connections', 'case', caseId, 'graph'] as const,
  documents: (caseId: string) => ['documents', 'case', caseId] as const,
  timeline: (caseId: string) => ['timeline', 'case', caseId] as const,
  voiceRecords: (caseId: string) => ['cases', caseId, 'voice-records'] as const,
}

export function useCases(): UseQueryResult<Case[]> {
  return useQuery({
    queryKey: keys.cases,
    queryFn: async () => (await api.get<Case[]>('/cases')).data,
    staleTime: 30_000,
  })
}

export function useCase(id: string | undefined) {
  return useQuery({
    queryKey: id ? keys.case(id) : ['cases', '_'],
    queryFn: async () => (await api.get<Case>(`/cases/${id}`)).data,
    enabled: !!id,
  })
}

export function useCaseStats(id: string | undefined) {
  return useQuery({
    queryKey: id ? keys.caseStats(id) : ['cases', '_', 'stats'],
    queryFn: async () => (await api.get<CaseStats>(`/cases/${id}/stats`)).data,
    enabled: !!id,
    refetchOnWindowFocus: false,
  })
}

export function useEntities(caseId: string | undefined) {
  return useQuery({
    queryKey: caseId ? keys.entities(caseId) : ['entities', '_'],
    queryFn: async () => (await api.get<Entity[]>(`/entities/case/${caseId}`)).data,
    enabled: !!caseId,
  })
}

export function useConnections(caseId: string | undefined) {
  return useQuery({
    queryKey: caseId ? keys.connections(caseId) : ['connections', '_'],
    queryFn: async () => (await api.get<{ nodes: any[]; edges: any[] } | EntityConnection[]>(`/connections/case/${caseId}/graph`)).data,
    enabled: !!caseId,
  })
}

export function useDocuments(caseId: string | undefined) {
  return useQuery({
    queryKey: caseId ? keys.documents(caseId) : ['documents', '_'],
    queryFn: async () => (await api.get<InvestigativeDocument[]>(`/documents/case/${caseId}`)).data,
    enabled: !!caseId,
  })
}

export function useTimeline(caseId: string | undefined) {
  return useQuery({
    queryKey: caseId ? keys.timeline(caseId) : ['timeline', '_'],
    queryFn: async () => (await api.get<TimelineEvent[]>(`/timeline/case/${caseId}`)).data,
    enabled: !!caseId,
  })
}

export function useAnalyticsOverview(caseId: string | undefined) {
  return useQuery({
    queryKey: caseId ? ['analytics', caseId, 'overview'] : ['analytics', '_'],
    queryFn: async () => (await api.get<any>(`/analytics/case/${caseId}/overview`)).data,
    enabled: !!caseId,
  })
}

export function useEntityNetwork(caseId: string | undefined) {
  return useQuery({
    queryKey: caseId ? ['analytics', caseId, 'entity-network'] : ['analytics', '_', 'en'],
    queryFn: async () => (await api.get<any>(`/analytics/case/${caseId}/entity-network`)).data,
    enabled: !!caseId,
  })
}

export function useDocumentCoverage(caseId: string | undefined) {
  return useQuery({
    queryKey: caseId ? ['analytics', caseId, 'doc-coverage'] : ['analytics', '_', 'dc'],
    queryFn: async () => (await api.get<any>(`/analytics/case/${caseId}/document-coverage`)).data,
    enabled: !!caseId,
  })
}

export function useTimelineCompleteness(caseId: string | undefined) {
  return useQuery({
    queryKey: caseId ? ['analytics', caseId, 'timeline-completeness'] : ['analytics', '_', 'tc'],
    queryFn: async () => (await api.get<any>(`/analytics/case/${caseId}/timeline-completeness`)).data,
    enabled: !!caseId,
  })
}

export function useCredibilityDistribution(caseId: string | undefined) {
  return useQuery({
    queryKey: caseId ? ['analytics', caseId, 'credibility'] : ['analytics', '_', 'cd'],
    queryFn: async () => (await api.get<any>(`/analytics/case/${caseId}/credibility-distribution`)).data,
    enabled: !!caseId,
  })
}

export function useVoiceRecords(caseId: string | undefined) {
  return useQuery({
    queryKey: caseId ? keys.voiceRecords(caseId) : ['cases', '_', 'voice-records'],
    queryFn: async () => (await api.get<VoiceRecord[]>(`/cases/${caseId}/voice-records`)).data,
    enabled: !!caseId,
  })
}

export function useCreateCase() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (payload: { title: string; description?: string; classification: string; tags: string[] }) =>
      (await api.post<Case>('/cases', payload)).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.cases }),
  })
}

export function useUpdateCase(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (payload: Partial<{ title: string; description: string; status: string; classification: string; tags: string[] }>) =>
      (await api.patch<Case>(`/cases/${id}`, payload)).data,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: keys.case(id) })
      qc.invalidateQueries({ queryKey: keys.cases })
    },
  })
}
