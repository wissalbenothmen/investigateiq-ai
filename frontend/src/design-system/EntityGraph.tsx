import React, { useEffect, useMemo, useRef } from 'react'
import { forceCenter, forceCollide, forceLink, forceManyBody, forceSimulation, type Simulation, type SimulationLinkDatum, type SimulationNodeDatum } from 'd3-force'
import { select } from 'd3-selection'
import { drag } from 'd3-drag'
import { zoom, zoomIdentity } from 'd3-zoom'
import { cn } from '../lib/cn'

type EntityNode = SimulationNodeDatum & {
  id: string
  label: string
  type: 'person' | 'organization' | 'location' | 'asset' | 'event'
  risk_level: 'unknown' | 'low' | 'medium' | 'high' | 'critical'
  mention_count?: number
}

type EntityEdge = SimulationLinkDatum<EntityNode> & {
  id: string
  source: string | EntityNode
  target: string | EntityNode
  label: string
  confidence: number
}

interface EntityGraphProps {
  nodes: { id: string; label: string; type: EntityNode['type']; risk_level: EntityNode['risk_level']; mention_count?: number }[]
  edges: { id: string; source: string; target: string; label: string; confidence: number }[]
  height?: number
  className?: string
}

const TYPE_COLOR: Record<EntityNode['type'], string> = {
  person: '#a78bfa',        // brand-400
  organization: '#60a5fa',  // info-400
  location: '#22d3ee',      // accent-400
  asset: '#fbbf24',         // warning-400
  event: '#f87171',         // danger-400
}

const RISK_RING: Record<EntityNode['risk_level'], string> = {
  unknown: '#3f3f55',
  low: '#10b981',
  medium: '#f59e0b',
  high: '#f97316',
  critical: '#ef4444',
}

export const EntityGraph: React.FC<EntityGraphProps> = ({ nodes, edges, height = 520, className }) => {
  const svgRef = useRef<SVGSVGElement>(null)

  // Stable copies so the simulation doesn't mutate React state.
  const nodesData = useMemo<EntityNode[]>(() => nodes.map(n => ({ ...n })), [nodes])
  const edgesData = useMemo<EntityEdge[]>(() => edges.map(e => ({ ...e })), [edges])

  useEffect(() => {
    if (!svgRef.current) return
    const svg = select(svgRef.current)
    svg.selectAll('*').remove()

    const width = svgRef.current.clientWidth || 800

    const defs = svg.append('defs')
    defs.append('marker')
      .attr('id', 'iiq-arrow')
      .attr('viewBox', '0 -5 10 10')
      .attr('refX', 22)
      .attr('refY', 0)
      .attr('markerWidth', 6)
      .attr('markerHeight', 6)
      .attr('orient', 'auto')
      .append('path').attr('d', 'M0,-5L10,0L0,5').attr('fill', '#475569')

    const g = svg.append('g')

    const link = g.append('g')
      .attr('stroke-opacity', 0.6)
      .selectAll('line')
      .data(edgesData)
      .join('line')
      .attr('stroke', '#475569')
      .attr('stroke-width', d => Math.max(1, (d.confidence ?? 50) / 30))
      .attr('marker-end', 'url(#iiq-arrow)')

    const nodeG = g.append('g')
      .selectAll('g.node')
      .data(nodesData, (d: any) => d.id)
      .join('g')
      .attr('class', 'node')
      .style('cursor', 'grab')

    nodeG.append('circle')
      .attr('r', d => 14 + Math.min((d.mention_count ?? 0) / 4, 12))
      .attr('fill', d => TYPE_COLOR[d.type] ?? '#a78bfa')
      .attr('fill-opacity', 0.18)
      .attr('stroke', d => RISK_RING[d.risk_level] ?? '#3f3f55')
      .attr('stroke-width', 2.5)

    nodeG.append('circle')
      .attr('r', 4)
      .attr('fill', d => TYPE_COLOR[d.type] ?? '#a78bfa')

    nodeG.append('text')
      .attr('dy', d => 14 + Math.min((d.mention_count ?? 0) / 4, 12) + 12)
      .attr('text-anchor', 'middle')
      .attr('fill', '#e4e4e7')
      .attr('font-size', 11)
      .attr('font-family', 'Inter, system-ui, sans-serif')
      .text(d => d.label.length > 28 ? d.label.slice(0, 26) + '…' : d.label)

    nodeG.append('title').text(d => `${d.label} · ${d.type} · risk: ${d.risk_level}`)

    const sim: Simulation<EntityNode, EntityEdge> = forceSimulation(nodesData)
      .force('link', forceLink<EntityNode, EntityEdge>(edgesData).id(d => d.id).distance(110).strength(0.6))
      .force('charge', forceManyBody().strength(-360))
      .force('center', forceCenter(width / 2, height / 2))
      .force('collide', forceCollide().radius(d => 26 + Math.min(((d as EntityNode).mention_count ?? 0) / 4, 12)))

    sim.on('tick', () => {
      link
        .attr('x1', d => (d.source as EntityNode).x ?? 0)
        .attr('y1', d => (d.source as EntityNode).y ?? 0)
        .attr('x2', d => (d.target as EntityNode).x ?? 0)
        .attr('y2', d => (d.target as EntityNode).y ?? 0)
      nodeG.attr('transform', d => `translate(${d.x ?? 0}, ${d.y ?? 0})`)
    })

    const dragHandler = drag<SVGGElement, EntityNode>()
      .on('start', (event, d) => {
        if (!event.active) sim.alphaTarget(0.3).restart()
        d.fx = d.x; d.fy = d.y
      })
      .on('drag', (event, d) => {
        d.fx = event.x; d.fy = event.y
      })
      .on('end', (event, d) => {
        if (!event.active) sim.alphaTarget(0)
        d.fx = null; d.fy = null
      })

    nodeG.call(dragHandler as any)

    const zoomHandler = zoom<SVGSVGElement, unknown>()
      .scaleExtent([0.4, 3])
      .on('zoom', e => g.attr('transform', e.transform))

    svg.call(zoomHandler as any).call(zoomHandler.transform as any, zoomIdentity)

    return () => {
      sim.stop()
    }
  }, [nodesData, edgesData, height])

  if (nodes.length === 0) {
    return (
      <div className={cn('iiq-card iiq-grid-bg flex items-center justify-center text-zinc-500 text-sm', className)} style={{ height }}>
        No entities yet for this case.
      </div>
    )
  }

  return (
    <div className={cn('iiq-card relative overflow-hidden', className)}>
      <div className="absolute top-3 left-3 right-3 z-10 flex items-center gap-3 text-xs text-zinc-400">
        <span className="flex items-center gap-1.5"><span className="iiq-dot bg-brand-400" /> person</span>
        <span className="flex items-center gap-1.5"><span className="iiq-dot bg-info-400" /> org</span>
        <span className="flex items-center gap-1.5"><span className="iiq-dot bg-accent-400" /> location</span>
        <span className="flex items-center gap-1.5"><span className="iiq-dot bg-warning-400" /> asset</span>
        <span className="ml-auto text-zinc-500">{nodes.length} nodes · {edges.length} edges · drag to rearrange · scroll to zoom</span>
      </div>
      <svg ref={svgRef} width="100%" height={height} role="img" aria-label={`Entity relationship graph with ${nodes.length} nodes and ${edges.length} connections`}>
        <title>Entity relationship graph</title>
      </svg>
    </div>
  )
}
