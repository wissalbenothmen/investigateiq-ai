import React from 'react'
import { useParams } from 'react-router-dom'
import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from 'recharts'
import { Activity, BarChart3, Brain, Gauge, Network, ShieldCheck, Sparkles } from 'lucide-react'
import {
  useAnalyticsOverview, useCredibilityDistribution, useDocumentCoverage,
  useEntityNetwork, useTimelineCompleteness,
} from '../../api/queries'
import { Card, CardBody, CardHeader } from '../../design-system/Card'
import { Stat } from '../../design-system/Stat'
import { Skeleton } from '../../design-system/Skeleton'

const COLORS = ['#a78bfa', '#22d3ee', '#34d399', '#fbbf24', '#f87171', '#60a5fa', '#f97316']

export const AnalyticsTab: React.FC = () => {
  const { caseId = '' } = useParams<{ caseId: string }>()
  const overview = useAnalyticsOverview(caseId)
  const network = useEntityNetwork(caseId)
  const docCov = useDocumentCoverage(caseId)
  const timeline = useTimelineCompleteness(caseId)
  const cred = useCredibilityDistribution(caseId)

  const loading = overview.isLoading || network.isLoading || docCov.isLoading

  if (loading) return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      {[0, 1, 2, 3, 4, 5].map(i => <Skeleton key={i} className="h-48 w-full" />)}
    </div>
  )

  const entityTypes = network.data?.by_type ?? {}
  const entityTypeData = Object.entries(entityTypes).map(([type, value]) => ({ name: type, value: value as number }))

  const docTypes = docCov.data?.by_type ?? {}
  const docTypeData = Object.entries(docTypes).map(([name, value]) => ({ name, value: value as number }))

  const credBuckets = cred.data?.distribution ?? {}
  const credData = Object.entries(credBuckets).map(([name, value]) => ({ name: name.replace(/_/g, ' '), value: value as number }))

  const topConnected = network.data?.top_connected_entities ?? []

  return (
    <div className="space-y-5">
      {/* KPI strip — AI-themed */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        <Stat label="Network Density" value={`${((network.data?.density ?? 0) * 100).toFixed(1)}%`} accent="brand" icon={<Network size={14} />} />
        <Stat label="Avg Credibility" value={cred.data?.average_score ?? '–'} accent="success" icon={<ShieldCheck size={14} />} />
        <Stat label="Doc Types" value={Object.keys(docTypes).length} accent="info" icon={<BarChart3 size={14} />} />
        <Stat label="Timeline Coverage" value={`${(timeline.data?.coverage_percentage ?? 0).toFixed(0)}%`} accent="warning" icon={<Activity size={14} />} />
        <Stat label="Significant Gaps" value={timeline.data?.significant_gaps_count ?? 0} accent="danger" icon={<Gauge size={14} />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Entity types donut */}
        <Card>
          <CardHeader>
            <h3 className="text-sm font-semibold text-zinc-100 flex items-center gap-2">
              <Brain size={14} className="text-brand-300" aria-hidden /> Entities by Type
            </h3>
            <span className="text-2xs text-zinc-500">{network.data?.node_count ?? 0} total · {network.data?.edge_count ?? 0} edges</span>
          </CardHeader>
          <CardBody>
            <ResponsiveContainer width="100%" height={240}>
              <PieChart>
                <Pie data={entityTypeData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={86} innerRadius={50} paddingAngle={2}>
                  {entityTypeData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} stroke="#0b0b1a" strokeWidth={2} />)}
                </Pie>
                <Tooltip contentStyle={{ background: '#111127', border: '1px solid #2d2d44', borderRadius: 8, color: '#e4e4e7', fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 11, color: '#a1a1aa' }} />
              </PieChart>
            </ResponsiveContainer>
          </CardBody>
        </Card>

        {/* Top connected entities */}
        <Card>
          <CardHeader>
            <h3 className="text-sm font-semibold text-zinc-100 flex items-center gap-2">
              <Sparkles size={14} className="text-accent-400" aria-hidden /> Top Connected Entities
            </h3>
          </CardHeader>
          <CardBody>
            {topConnected.length === 0 ? (
              <p className="text-sm text-zinc-500">No connections yet.</p>
            ) : (
              <ResponsiveContainer width="100%" height={240}>
                <BarChart data={topConnected} layout="vertical" margin={{ left: 8, right: 24 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1f1f2e" />
                  <XAxis type="number" stroke="#71717a" fontSize={11} />
                  <YAxis dataKey="name" type="category" stroke="#71717a" fontSize={11} width={120} />
                  <Tooltip contentStyle={{ background: '#111127', border: '1px solid #2d2d44', borderRadius: 8, color: '#e4e4e7', fontSize: 12 }} cursor={{ fill: '#1f1f2e' }} />
                  <Bar dataKey="degree" fill="#8b5cf6" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardBody>
        </Card>

        {/* Document type coverage */}
        <Card>
          <CardHeader>
            <h3 className="text-sm font-semibold text-zinc-100 flex items-center gap-2">
              <BarChart3 size={14} className="text-info-400" aria-hidden /> Document Coverage by Type
            </h3>
            <span className="text-2xs text-zinc-500">{docCov.data?.total_documents ?? 0} docs · avg credibility {docCov.data?.average_credibility_score ?? 0}</span>
          </CardHeader>
          <CardBody>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={docTypeData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f1f2e" />
                <XAxis dataKey="name" stroke="#71717a" fontSize={10} angle={-15} textAnchor="end" interval={0} height={60} />
                <YAxis stroke="#71717a" fontSize={11} />
                <Tooltip contentStyle={{ background: '#111127', border: '1px solid #2d2d44', borderRadius: 8, color: '#e4e4e7', fontSize: 12 }} cursor={{ fill: '#1f1f2e' }} />
                <Bar dataKey="value" fill="#22d3ee" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardBody>
        </Card>

        {/* Credibility distribution */}
        <Card>
          <CardHeader>
            <h3 className="text-sm font-semibold text-zinc-100 flex items-center gap-2">
              <ShieldCheck size={14} className="text-success-400" aria-hidden /> Source Credibility Distribution
            </h3>
            <span className="text-2xs text-zinc-500">median {cred.data?.median_score ?? '–'} · range {cred.data?.min_score ?? '–'}–{cred.data?.max_score ?? '–'}</span>
          </CardHeader>
          <CardBody>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={credData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f1f2e" />
                <XAxis dataKey="name" stroke="#71717a" fontSize={10} angle={-15} textAnchor="end" interval={0} height={60} />
                <YAxis stroke="#71717a" fontSize={11} />
                <Tooltip contentStyle={{ background: '#111127', border: '1px solid #2d2d44', borderRadius: 8, color: '#e4e4e7', fontSize: 12 }} cursor={{ fill: '#1f1f2e' }} />
                <Bar dataKey="value" fill="#34d399" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardBody>
        </Card>
      </div>
    </div>
  )
}

export default AnalyticsTab
