import { useState } from 'react';
import {
  Legend,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts';
import { BarChart3, Table2 } from 'lucide-react';
import type { PotentialDNAAxis } from '@/types/platform';
import { Button } from '@/components/ui/button';

interface PotentialDnaRadarProps {
  axes: PotentialDNAAxis[];
}

export function PotentialDnaRadar({ axes }: PotentialDnaRadarProps) {
  const [viewMode, setViewMode] = useState<'chart' | 'table'>('chart');

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-muted-foreground">
          Separates self/resume claims from evidence-verified proficiency against target role benchmarks.
        </p>
        <div className="inline-flex rounded-md border border-border bg-muted/50 p-0.5">
          <Button
            type="button"
            variant={viewMode === 'chart' ? 'secondary' : 'ghost'}
            size="sm"
            className="h-7 px-2.5 text-xs"
            onClick={() => setViewMode('chart')}
          >
            <BarChart3 className="h-3.5 w-3.5" />
            Radar
          </Button>
          <Button
            type="button"
            variant={viewMode === 'table' ? 'secondary' : 'ghost'}
            size="sm"
            className="h-7 px-2.5 text-xs"
            onClick={() => setViewMode('table')}
          >
            <Table2 className="h-3.5 w-3.5" />
            Matrix
          </Button>
        </div>
      </div>

      {viewMode === 'chart' ? (
        <div className="h-[310px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <RadarChart cx="50%" cy="50%" outerRadius="72%" data={axes}>
              <PolarGrid stroke="hsl(var(--border))" />
              <PolarAngleAxis
                dataKey="dimension"
                tick={{ fill: 'hsl(var(--muted-foreground))', fontSize: 11 }}
              />
              <PolarRadiusAxis
                angle={30}
                domain={[0, 100]}
                tick={{ fill: 'hsl(var(--muted-foreground))', fontSize: 10 }}
              />
              <Radar
                name="Target Role Benchmark"
                dataKey="target_role_benchmark"
                stroke="#64748B"
                fill="#64748B"
                fillOpacity={0.08}
                strokeDasharray="4 4"
                strokeWidth={1.5}
              />
              <Radar
                name="Claimed (Resume / Self)"
                dataKey="claimed_score"
                stroke="#D97706"
                fill="#D97706"
                fillOpacity={0.14}
                strokeWidth={1.75}
              />
              <Radar
                name="Verified (Evidence-Backed)"
                dataKey="verified_score"
                stroke="#4F46E5"
                fill="#4F46E5"
                fillOpacity={0.28}
                strokeWidth={2.25}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: 'hsl(var(--card))',
                  borderColor: 'hsl(var(--border))',
                  borderRadius: '0.5rem',
                  fontSize: '12px',
                  color: 'hsl(var(--foreground))',
                }}
              />
              <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '8px' }} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <div className="overflow-x-auto rounded-md border border-border">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border bg-muted/50 text-muted-foreground">
              <tr>
                <th className="px-3 py-2 font-medium">Dimension</th>
                <th className="px-3 py-2 font-medium text-right">Claimed</th>
                <th className="px-3 py-2 font-medium text-right">Verified</th>
                <th className="px-3 py-2 font-medium text-right">Target</th>
                <th className="px-3 py-2 font-medium text-right">Evidence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {axes.map((axis) => (
                <tr key={axis.dimension} className="hover:bg-muted/30">
                  <td className="px-3 py-2 font-medium text-foreground">{axis.dimension}</td>
                  <td className="px-3 py-2 text-right font-mono text-amber-600 dark:text-amber-400">
                    {axis.claimed_score}%
                  </td>
                  <td className="px-3 py-2 text-right font-mono font-semibold text-primary">
                    {axis.verified_score}%
                  </td>
                  <td className="px-3 py-2 text-right font-mono text-muted-foreground">
                    {axis.target_role_benchmark}%
                  </td>
                  <td className="px-3 py-2 text-right font-mono">{axis.evidence_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
