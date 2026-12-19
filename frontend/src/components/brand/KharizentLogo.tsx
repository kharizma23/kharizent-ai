import { cn } from '@/lib/utils';

interface KharizentLogoProps {
  className?: string;
  showWordmark?: boolean;
  size?: 'sm' | 'md' | 'lg';
}

/**
 * Original geometric vector emblem for KHARIZENT AI.
 * Represents the Personal Career Digital Twin: dual mirrored vector lattices
 * converging around a verified core node inside an architectural hexagon.
 */
export function KharizentLogo({
  className,
  showWordmark = true,
  size = 'md',
}: KharizentLogoProps) {
  const iconDimensions =
    size === 'sm' ? 'h-7 w-7' : size === 'lg' ? 'h-10 w-10' : 'h-8 w-8';

  return (
    <div className={cn('inline-flex items-center gap-2.5 select-none', className)}>
      <svg
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className={cn(iconDimensions, 'shrink-0')}
        aria-hidden="true"
      >
        <rect
          x="2"
          y="2"
          width="36"
          height="36"
          rx="9"
          className="fill-navy-900 dark:fill-navy-800 stroke-slate-700/60"
          strokeWidth="1.2"
        />
        {/* Twin left lattice */}
        <path
          d="M12.5 11V29M12.5 20L21 11.5M12.5 20L21 28.5"
          stroke="#E2E8F0"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        {/* Digital twin mirrored reflection node */}
        <path
          d="M27.5 13V27M27.5 20L22.5 15M27.5 20L22.5 25"
          stroke="#818CF8"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        {/* Verified core node */}
        <circle cx="20" cy="20" r="2.2" fill="#4F46E5" stroke="#EEF2FF" strokeWidth="1.1" />
      </svg>

      {showWordmark && (
        <div className="flex flex-col leading-none">
          <span className="font-display text-sm font-bold tracking-[0.12em] text-foreground uppercase">
            Kharizent <span className="text-primary">AI</span>
          </span>
          <span className="text-[10px] font-medium tracking-wide text-muted-foreground">
            Personal Career Digital Twin
          </span>
        </div>
      )}
    </div>
  );
}
