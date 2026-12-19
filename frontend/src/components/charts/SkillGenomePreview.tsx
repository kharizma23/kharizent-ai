import { useMemo, useState } from 'react';
import {
  Background,
  Controls,
  MarkerType,
  ReactFlow,
  type Edge,
  type Node,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { List, Network } from 'lucide-react';
import type { SkillGenomeEdge, SkillGenomeNode } from '@/types/platform';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';

interface SkillGenomePreviewProps {
  nodes: SkillGenomeNode[];
  edges: SkillGenomeEdge[];
}

const NODE_STYLES: Record<
  SkillGenomeNode['node_type'],
  { border: string; badge: 'success' | 'warning' | 'danger' | 'default'; label: string }
> = {
  verified_skill: { border: '#059669', badge: 'success', label: 'Verified' },
  partial_skill: { border: '#D97706', badge: 'warning', label: 'Partial' },
  missing_skill: { border: '#DC2626', badge: 'danger', label: 'Gap' },
  target_role: { border: '#4F46E5', badge: 'default', label: 'Target Role' },
};

export function SkillGenomePreview({ nodes, edges }: SkillGenomePreviewProps) {
  const [viewMode, setViewMode] = useState<'graph' | 'list'>('graph');
  const [selectedNodeId, setSelectedNodeId] = useState<string>(nodes[0]?.id ?? '');

  const flowNodes: Node[] = useMemo(
    () =>
      nodes.map((node) => {
        const style = NODE_STYLES[node.node_type];
        return {
          id: node.id,
          position: { x: node.x, y: node.y },
          data: {
            label: (
              <div className="text-left">
                <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  {style.label}
                </div>
                <div className="text-xs font-semibold text-slate-900 dark:text-slate-100">
                  {node.label}
                </div>
                <div className="mt-0.5 font-mono text-[10px] text-slate-600 dark:text-slate-300">
                  {node.proficiency}% / {node.required}% req
                </div>
              </div>
            ),
          },
          style: {
            border: `2px solid ${style.border}`,
            borderRadius: '8px',
            padding: '8px 10px',
            backgroundColor: 'hsl(var(--card))',
            width: 175,
            boxShadow: '0 1px 3px rgba(15, 23, 42, 0.08)',
          },
        };
      }),
    [nodes],
  );

  const flowEdges: Edge[] = useMemo(
    () =>
      edges.map((edge) => ({
        id: edge.id,
        source: edge.source,
        target: edge.target,
        label: edge.relation.replace('_', ' '),
        markerEnd: { type: MarkerType.ArrowClosed, width: 14, height: 14 },
        style: {
          stroke: edge.relation === 'critical_gap' ? '#DC2626' : '#64748B',
          strokeWidth: 1.5,
        },
        labelStyle: { fontSize: 10, fill: 'hsl(var(--muted-foreground))' },
      })),
    [edges],
  );

  const selectedNode = nodes.find((n) => n.id === selectedNodeId) ?? nodes[0];

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
          <Badge variant="success">Verified</Badge>
          <Badge variant="warning">Partial</Badge>
          <Badge variant="danger">Critical Gap</Badge>
          <Badge variant="default">Target Role</Badge>
        </div>
        <div className="inline-flex rounded-md border border-border bg-muted/50 p-0.5">
          <Button
            type="button"
            variant={viewMode === 'graph' ? 'secondary' : 'ghost'}
            size="sm"
            className="h-7 px-2.5 text-xs"
            onClick={() => setViewMode('graph')}
          >
            <Network className="h-3.5 w-3.5" />
            Graph
          </Button>
          <Button
            type="button"
            variant={viewMode === 'list' ? 'secondary' : 'ghost'}
            size="sm"
            className="h-7 px-2.5 text-xs"
            onClick={() => setViewMode('list')}
          >
            <List className="h-3.5 w-3.5" />
            Accessible List
          </Button>
        </div>
      </div>

      {viewMode === 'graph' ? (
        <div className="h-[290px] w-full overflow-hidden rounded-md border border-border bg-muted/20">
          <ReactFlow
            nodes={flowNodes}
            edges={flowEdges}
            fitView
            fitViewOptions={{ padding: 0.2 }}
            onNodeClick={(_, node) => setSelectedNodeId(node.id)}
            nodesDraggable={false}
            nodesConnectable={false}
          >
            <Background gap={18} size={1} />
            <Controls showInteractive={false} />
          </ReactFlow>
        </div>
      ) : (
        <div className="space-y-2 rounded-md border border-border p-3">
          {nodes.map((node) => {
            const style = NODE_STYLES[node.node_type];
            const outgoing = edges.filter((e) => e.source === node.id);
            return (
              <div
                key={node.id}
                className="flex flex-col justify-between gap-2 rounded-md border border-border bg-card p-3 sm:flex-row sm:items-center"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-foreground">{node.label}</span>
                    <Badge variant={style.badge}>{style.label}</Badge>
                  </div>
                  <p className="mt-0.5 text-[11px] text-muted-foreground">
                    Category: {node.category} • Unlocks:{' '}
                    {outgoing.length > 0
                      ? outgoing
                          .map((e) => nodes.find((n) => n.id === e.target)?.label ?? e.target)
                          .join(', ')
                      : 'Target Role Outcome'}
                  </p>
                </div>
                <div className="font-mono text-xs text-foreground">
                  {node.proficiency}% / {node.required}%
                </div>
              </div>
            );
          })}
        </div>
      )}

      {selectedNode && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border bg-muted/30 px-3 py-2 text-xs">
          <span>
            <span className="font-semibold text-foreground">Selected Node: </span>
            {selectedNode.label} ({selectedNode.category})
          </span>
          <span className="font-mono text-muted-foreground">
            Current {selectedNode.proficiency}% vs Required {selectedNode.required}%
          </span>
        </div>
      )}
    </div>
  );
}
