import React, { useMemo } from 'react'
import { Background, Controls, ReactFlow } from '@xyflow/react'
import '@xyflow/react/dist/style.css'

export default function MindMapView({ graph }) {
  const { nodes, edges } = useMemo(() => {
    const rawNodes = graph?.nodes || []
    const rawEdges = graph?.edges || []
    const byLevel = {}
    rawNodes.forEach((n) => {
      const lv = n.level ?? 0
      byLevel[lv] = byLevel[lv] || []
      byLevel[lv].push(n)
    })

    const rfNodes = []
    Object.entries(byLevel).forEach(([lvStr, list]) => {
      const lv = Number(lvStr)
      list.forEach((n, idx) => {
        rfNodes.push({
          id: String(n.id),
          position: { x: idx * 200, y: lv * 110 },
          data: { label: n.label },
          style: {
            background: lv === 0 ? '#4f46e5' : lv === 1 ? '#eef2ff' : '#ffffff',
            color: lv === 0 ? '#ffffff' : '#0f172a',
            border: lv === 0 ? '2px solid #4338ca' : '1px solid #cbd5e1',
            borderRadius: 10,
            fontSize: 12,
            fontWeight: lv === 0 ? 700 : 500,
            padding: '8px 12px',
            width: 170,
          },
        })
      })
    })

    const rfEdges = rawEdges.map((e, i) => ({
      id: String(e.id || i),
      source: String(e.source),
      target: String(e.target),
      animated: true,
    }))
    return { nodes: rfNodes, edges: rfEdges }
  }, [graph])

  if (!nodes.length) return null

  return (
    <div className="h-72 w-full rounded-xl border border-slate-200 dark:border-slate-700 overflow-hidden bg-slate-50 dark:bg-slate-950">
      <ReactFlow nodes={nodes} edges={edges} fitView>
        <Background />
        <Controls />
      </ReactFlow>
    </div>
  )
}
