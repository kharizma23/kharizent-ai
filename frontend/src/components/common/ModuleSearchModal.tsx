import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Search, X } from 'lucide-react';
import type { SignatureModuleInfo } from '@/types/platform';

interface ModuleSearchModalProps {
  open: boolean;
  onClose: () => void;
  modules: SignatureModuleInfo[];
}

const MODULE_ROUTES: Record<string, string> = {
  'kharizent-twin': '/my-twin',
  'potential-dna': '/dashboard',
  'proofvault': '/twin-core?tab=proofvault',
  'gapmatrix': '/twin-core?tab=explorer',
  'opportunity-radar': '/twin-core?tab=explorer',
  'nextmove-engine': '/dashboard',
  'futurelab': '/futurelab?tab=simulator',
  'skillgenome': '/futurelab?tab=genome',
  'resumelens': '/career-prep?tab=resumelens',
  'rolesync': '/career-prep?tab=rolesync',
  'pathforge': '/pathforge',
  'codearena': '/assessments?tab=codearena',
  'apticore': '/assessments?tab=apticore',
  'interviewlab': '/intelligence?tab=interview',
  'growthpulse': '/intelligence?tab=growthpulse',
  'career-copilot': '/intelligence?tab=copilot',
};

export function ModuleSearchModal({ open, onClose, modules }: ModuleSearchModalProps) {
  const [query, setQuery] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    if (!open) {
      setQuery('');
      return;
    }
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [open, onClose]);

  const searchable = useMemo(
    () => modules.filter((m) => m.id !== 'institutional-intelligence'),
    [modules],
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return searchable;
    return searchable.filter(
      (mod) =>
        mod.name.toLowerCase().includes(q) ||
        mod.subtitle.toLowerCase().includes(q) ||
        mod.description.toLowerCase().includes(q),
    );
  }, [searchable, query]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-slate-950/60 px-4 pt-20 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label="Jump to KHARIZENT AI tool"
      onClick={onClose}
    >
      <div
        className="w-full max-w-xl overflow-hidden rounded-lg border border-border bg-card shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2 border-b border-border px-3.5 py-2.5">
          <Search className="h-4 w-4 text-muted-foreground" />
          <input
            type="text"
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Jump to tool (e.g., ResumeLens, FutureLab, PathForge, AptiCore)..."
            className="w-full bg-transparent text-sm text-foreground placeholder:text-muted-foreground focus:outline-none"
          />
          <button
            type="button"
            onClick={onClose}
            aria-label="Close search"
            className="rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="max-h-80 divide-y divide-border overflow-y-auto">
          {filtered.length === 0 ? (
            <div className="px-4 py-8 text-center text-xs text-muted-foreground">
              No tool matched &ldquo;{query}&rdquo;.
            </div>
          ) : (
            filtered.map((mod) => (
              <button
                key={mod.id}
                type="button"
                onClick={() => {
                  onClose();
                  navigate(MODULE_ROUTES[mod.id] ?? '/dashboard');
                }}
                className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left transition-colors hover:bg-muted/60"
              >
                <div className="min-w-0">
                  <div className="text-sm font-medium text-foreground">{mod.name}</div>
                  <p className="mt-0.5 truncate text-xs text-muted-foreground">{mod.subtitle}</p>
                </div>
                <ArrowRight className="h-4 w-4 shrink-0 text-muted-foreground" />
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
