import { useQuery } from '@tanstack/react-query';
import { CheckCircle2, Database, RefreshCw, Server } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { fetchHealth, fetchPlatformOverview } from '@/services/apiClient';

export function ModuleRoadmapPage() {
  const healthQuery = useQuery({
    queryKey: ['health'],
    queryFn: fetchHealth,
  });

  const overviewQuery = useQuery({
    queryKey: ['platform-overview'],
    queryFn: fetchPlatformOverview,
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight text-foreground">
            System Architecture & Health
          </h1>
          <p className="mt-1 text-xs text-muted-foreground sm:text-sm">
            Live FastAPI telemetry, MongoDB readiness status, and the 17-module implementation plan.
          </p>
        </div>
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={() => healthQuery.refetch()}
          disabled={healthQuery.isFetching}
        >
          <RefreshCw className={`h-3.5 w-3.5 ${healthQuery.isFetching ? 'animate-spin' : ''}`} />
          Refresh Health
        </Button>
      </div>

      {/* Live Backend & Database Health */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="flex items-center gap-2 text-sm">
                <Server className="h-4 w-4 text-primary" />
                FastAPI Backend Service
              </CardTitle>
              {healthQuery.data && (
                <Badge variant={healthQuery.data.status === 'healthy' ? 'success' : 'warning'}>
                  {healthQuery.data.status.toUpperCase()}
                </Badge>
              )}
            </div>
            <CardDescription>Endpoint: GET /api/v1/health</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-xs">
            {healthQuery.isLoading ? (
              <Skeleton className="h-20 w-full" />
            ) : healthQuery.isError || !healthQuery.data ? (
              <div className="rounded border border-red-500/30 bg-red-500/10 p-3 text-red-700 dark:text-red-300">
                Backend API unreachable. Start Uvicorn on `127.0.0.1:8000` to inspect live health.
              </div>
            ) : (
              <dl className="grid grid-cols-2 gap-y-2">
                <dt className="text-muted-foreground">Service</dt>
                <dd className="font-mono font-medium">{healthQuery.data.service}</dd>
                <dt className="text-muted-foreground">Version / Env</dt>
                <dd className="font-mono">
                  v{healthQuery.data.version} ({healthQuery.data.environment})
                </dd>
                <dt className="text-muted-foreground">Current Phase</dt>
                <dd className="font-medium">{healthQuery.data.phase}</dd>
                <dt className="text-muted-foreground">Checked (UTC)</dt>
                <dd className="font-mono text-[11px]">{healthQuery.data.timestamp_utc}</dd>
              </dl>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="flex items-center gap-2 text-sm">
                <Database className="h-4 w-4 text-primary" />
                MongoDB Persistence Layer
              </CardTitle>
              {healthQuery.data && (
                <Badge
                  variant={
                    healthQuery.data.database.status === 'connected'
                      ? 'success'
                      : healthQuery.data.database.status === 'not_configured'
                        ? 'warning'
                        : 'danger'
                  }
                >
                  {healthQuery.data.database.status}
                </Badge>
              )}
            </div>
            <CardDescription>Configured via backend/.env (credentials never exposed)</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-xs">
            {healthQuery.isLoading ? (
              <Skeleton className="h-20 w-full" />
            ) : healthQuery.data ? (
              <>
                <dl className="grid grid-cols-2 gap-y-2">
                  <dt className="text-muted-foreground">Database Name</dt>
                  <dd className="font-mono font-medium">
                    {healthQuery.data.database.database_name}
                  </dd>
                  <dt className="text-muted-foreground">URI Configured</dt>
                  <dd className="font-mono">
                    {healthQuery.data.database.configured ? 'Yes' : 'No (Phase 2 target)'}
                  </dd>
                </dl>
                <p className="rounded border border-border bg-muted/40 p-2.5 text-[11px] text-muted-foreground">
                  {healthQuery.data.database.message}
                  {healthQuery.data.database.guidance
                    ? ` ${healthQuery.data.database.guidance}`
                    : ''}
                </p>
              </>
            ) : (
              <p className="text-muted-foreground">Waiting for backend telemetry.</p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Module Table */}
      <Card>
        <CardHeader>
          <CardTitle>Complete 17-Module Phased Delivery Matrix</CardTitle>
          <CardDescription>
            Each module directly reads from or writes verified evidence back to the Personal Career
            Digital Twin.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {overviewQuery.isLoading ? (
            <Skeleton className="h-64 w-full" />
          ) : (
            <div className="overflow-x-auto rounded-md border border-border">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-border bg-muted/50 text-muted-foreground">
                  <tr>
                    <th className="px-3.5 py-2.5 font-medium">#</th>
                    <th className="px-3.5 py-2.5 font-medium">Signature Module</th>
                    <th className="px-3.5 py-2.5 font-medium">Role in Twin Loop</th>
                    <th className="px-3.5 py-2.5 font-medium">Target Phase</th>
                    <th className="px-3.5 py-2.5 font-medium">Phase 1 Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {(overviewQuery.data?.modules ?? []).map((mod) => (
                    <tr key={mod.id} className="hover:bg-muted/30">
                      <td className="px-3.5 py-2.5 font-mono text-muted-foreground">
                        {String(mod.number).padStart(2, '0')}
                      </td>
                      <td className="px-3.5 py-2.5">
                        <div className="font-semibold text-foreground">{mod.name}</div>
                        <div className="text-[11px] text-muted-foreground">{mod.subtitle}</div>
                      </td>
                      <td className="max-w-md px-3.5 py-2.5 text-muted-foreground">
                        {mod.description}
                      </td>
                      <td className="px-3.5 py-2.5 font-mono text-[11px]">{mod.target_phase}</td>
                      <td className="px-3.5 py-2.5">
                        {mod.status === 'implemented' ? (
                          <Badge variant="success">
                            <CheckCircle2 className="h-3 w-3" />
                            Implemented
                          </Badge>
                        ) : mod.status === 'preview_active' ? (
                          <Badge variant="info">
                            <CheckCircle2 className="h-3 w-3" />
                            Preview Active
                          </Badge>
                        ) : (
                          <Badge variant="neutral">Deferred / Planned</Badge>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
