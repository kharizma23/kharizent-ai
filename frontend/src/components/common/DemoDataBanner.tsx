import { Info } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Badge } from '@/components/ui/badge';

interface DemoDataBannerProps {
  notice?: string;
}

export function DemoDataBanner({ notice }: DemoDataBannerProps) {
  return (
    <div
      role="status"
      aria-label="Sample demonstration data notice"
      className="flex flex-col gap-2 rounded-lg border border-amber-500/35 bg-amber-500/5 px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
    >
      <div className="flex items-start gap-2.5">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
        <div className="text-xs leading-relaxed text-foreground">
          <span className="font-semibold">Interactive Sample Profile: </span>
          <span className="text-muted-foreground">
            {notice ||
              'You are viewing synthetic sample data to explore how KHARIZENT AI separates claimed skills from verified proof.'}
          </span>
        </div>
      </div>
      <div className="flex shrink-0 items-center gap-2.5">
        <Badge variant="warning">Sample Demo</Badge>
        <Link to="/register" className="text-xs font-medium text-primary hover:underline">
          Create Your Own Twin
        </Link>
      </div>
    </div>
  );
}
