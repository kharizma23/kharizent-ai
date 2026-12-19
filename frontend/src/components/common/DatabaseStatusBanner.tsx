import { AlertTriangle, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import type { HealthResponse } from '@/types/platform';

interface DatabaseStatusBannerProps {
  health?: HealthResponse;
  isError: boolean;
  isFetching: boolean;
  onRetry: () => void;
}

export function DatabaseStatusBanner({
  health,
  isError,
  isFetching,
  onRetry,
}: DatabaseStatusBannerProps) {
  const dbDown = !isError && health?.database.status === 'unreachable';
  if (!isError && !dbDown) return null;

  const title = isError
    ? 'Backend Connection Temporarily Interrupted'
    : 'MongoDB Atlas Temporarily Unreachable';

  const description = isError
    ? 'Unable to reach the KHARIZENT AI backend API. Unsaved form entries on this page are preserved.'
    : `${health?.database.message ?? 'Database unreachable.'} ${health?.database.guidance ?? ''}`;

  return (
    <div
      role="alert"
      className="border-b border-amber-500/40 bg-amber-500/10 px-4 py-2.5 text-xs sm:px-6"
    >
      <div className="mx-auto flex max-w-[1360px] flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-2.5">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
          <div>
            <span className="font-semibold text-foreground">{title}: </span>
            <span className="text-muted-foreground">{description}</span>
          </div>
        </div>
        <Button
          type="button"
          size="sm"
          variant="outline"
          onClick={onRetry}
          disabled={isFetching}
          className="h-7 shrink-0 text-xs"
        >
          <RefreshCw className={`h-3 w-3 ${isFetching ? 'animate-spin' : ''}`} />
          {isFetching ? 'Reconnecting...' : 'Retry Connection'}
        </Button>
      </div>
    </div>
  );
}
