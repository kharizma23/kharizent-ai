import { useEffect, useId, useRef, useState, type KeyboardEvent } from 'react';
import { Check, ChevronDown, Plus, Search } from 'lucide-react';
import { cn } from '@/lib/utils';

export interface ComboboxOption {
  value: string;
  label: string;
  subtitle?: string;
  badge?: string;
}

interface SearchableComboboxProps {
  id?: string;
  label: string;
  placeholder: string;
  options: ComboboxOption[];
  value: string;
  onSelect: (option: ComboboxOption) => void;
  query?: string;
  onQueryChange?: (q: string) => void;
  isLoading?: boolean;
  hasMore?: boolean;
  onLoadMore?: () => void;
  customOptionLabel?: string;
  onSelectCustom?: (searchText: string) => void;
  footerNote?: string;
  error?: string;
}

export function SearchableCombobox({
  id,
  label,
  placeholder,
  options,
  value,
  onSelect,
  query,
  onQueryChange,
  isLoading = false,
  hasMore = false,
  onLoadMore,
  customOptionLabel,
  onSelectCustom,
  footerNote,
  error,
}: SearchableComboboxProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const listboxId = `${inputId}-listbox`;
  const containerRef = useRef<HTMLDivElement>(null);

  const [open, setOpen] = useState(false);
  const [internalQuery, setInternalQuery] = useState('');
  const [activeIndex, setActiveIndex] = useState(0);

  const isControlledQuery = typeof query === 'string' && typeof onQueryChange === 'function';
  const currentQuery = isControlledQuery ? query : internalQuery;

  const setQuery = (next: string) => {
    if (isControlledQuery) {
      onQueryChange(next);
    } else {
      setInternalQuery(next);
    }
  };

  const filteredOptions = isControlledQuery
    ? options
    : options.filter((opt) => {
        const q = currentQuery.trim().toLowerCase();
        if (!q) return true;
        return (
          opt.label.toLowerCase().includes(q) ||
          (opt.subtitle && opt.subtitle.toLowerCase().includes(q)) ||
          (opt.badge && opt.badge.toLowerCase().includes(q))
        );
      });

  const totalItems = filteredOptions.length + (customOptionLabel && onSelectCustom ? 1 : 0);

  useEffect(() => {
    const handleOutside = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleOutside);
    return () => document.removeEventListener('mousedown', handleOutside);
  }, []);

  useEffect(() => {
    setActiveIndex(0);
  }, [currentQuery, options.length]);

  const selectedOption = options.find((o) => o.value === value);
  const displayValue = open ? currentQuery : selectedOption?.label || value || '';

  const handleKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (!open && (event.key === 'ArrowDown' || event.key === 'Enter')) {
      setOpen(true);
      return;
    }
    if (!open) return;

    if (event.key === 'ArrowDown') {
      event.preventDefault();
      setActiveIndex((prev) => (totalItems > 0 ? (prev + 1) % totalItems : 0));
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      setActiveIndex((prev) => (totalItems > 0 ? (prev - 1 + totalItems) % totalItems : 0));
    } else if (event.key === 'Enter') {
      event.preventDefault();
      if (activeIndex < filteredOptions.length && filteredOptions[activeIndex]) {
        onSelect(filteredOptions[activeIndex]);
        setQuery('');
        setOpen(false);
      } else if (customOptionLabel && onSelectCustom) {
        onSelectCustom(currentQuery.trim());
        setOpen(false);
      }
    } else if (event.key === 'Escape') {
      setOpen(false);
    }
  };

  return (
    <div ref={containerRef} className="relative space-y-1.5">
      <label htmlFor={inputId} className="block text-xs font-medium text-foreground">
        {label}
      </label>

      <div className="relative">
        <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
        <input
          id={inputId}
          type="text"
          role="combobox"
          aria-expanded={open}
          aria-controls={listboxId}
          aria-autocomplete="list"
          aria-activedescendant={open && totalItems > 0 ? `${listboxId}-${activeIndex}` : undefined}
          value={displayValue}
          placeholder={placeholder}
          onFocus={() => {
            setOpen(true);
            if (!isControlledQuery) setInternalQuery('');
          }}
          onChange={(e) => {
            setQuery(e.target.value);
            if (!open) setOpen(true);
          }}
          onKeyDown={handleKeyDown}
          className={cn(
            'h-9 w-full rounded-md border bg-background pl-9 pr-8 text-sm text-foreground placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
            error ? 'border-red-500' : 'border-input',
          )}
        />
        <button
          type="button"
          tabIndex={-1}
          aria-label={`Toggle ${label} options`}
          onClick={() => setOpen((prev) => !prev)}
          className="absolute right-2 top-2 rounded p-0.5 text-muted-foreground hover:text-foreground"
        >
          <ChevronDown className="h-4 w-4" />
        </button>
      </div>

      {error && <p className="text-[11px] text-red-600 dark:text-red-400">{error}</p>}

      {open && (
        <div className="absolute z-40 mt-1 w-full overflow-hidden rounded-lg border border-border bg-card shadow-lg">
          <ul
            id={listboxId}
            role="listbox"
            className="max-h-60 divide-y divide-border/60 overflow-y-auto"
          >
            {isLoading && filteredOptions.length === 0 ? (
              <li className="px-3 py-4 text-center text-xs text-muted-foreground">
                Searching directory...
              </li>
            ) : filteredOptions.length === 0 ? (
              <li className="px-3 py-3 text-center text-xs text-muted-foreground">
                No matching entries found.
              </li>
            ) : (
              filteredOptions.map((opt, idx) => {
                const isSelected = opt.value === value;
                const isActive = idx === activeIndex;
                return (
                  <li
                    key={opt.value}
                    id={`${listboxId}-${idx}`}
                    role="option"
                    aria-selected={isSelected}
                    onMouseEnter={() => setActiveIndex(idx)}
                    onMouseDown={(e) => {
                      e.preventDefault();
                      onSelect(opt);
                      setQuery('');
                      setOpen(false);
                    }}
                    className={cn(
                      'flex cursor-pointer items-center justify-between gap-2 px-3 py-2 text-xs transition-colors',
                      isActive ? 'bg-primary/10 text-foreground' : 'hover:bg-muted/60',
                    )}
                  >
                    <div className="min-w-0">
                      <div className="truncate font-medium text-foreground">{opt.label}</div>
                      {opt.subtitle && (
                        <div className="truncate text-[11px] text-muted-foreground">
                          {opt.subtitle}
                        </div>
                      )}
                    </div>
                    <div className="flex shrink-0 items-center gap-1.5">
                      {opt.badge && (
                        <span className="rounded bg-muted px-1.5 py-0.5 text-[10px] text-muted-foreground">
                          {opt.badge}
                        </span>
                      )}
                      {isSelected && <Check className="h-3.5 w-3.5 text-primary" />}
                    </div>
                  </li>
                );
              })
            )}

            {hasMore && onLoadMore && (
              <li className="p-1.5 text-center">
                <button
                  type="button"
                  onMouseDown={(e) => {
                    e.preventDefault();
                    onLoadMore();
                  }}
                  className="w-full rounded py-1 text-xs font-medium text-primary hover:bg-muted"
                >
                  Load more results...
                </button>
              </li>
            )}

            {customOptionLabel && onSelectCustom && (
              <li
                id={`${listboxId}-${filteredOptions.length}`}
                role="option"
                aria-selected={false}
                onMouseEnter={() => setActiveIndex(filteredOptions.length)}
                onMouseDown={(e) => {
                  e.preventDefault();
                  onSelectCustom(currentQuery.trim());
                  setOpen(false);
                }}
                className={cn(
                  'flex cursor-pointer items-center gap-2 bg-muted/30 px-3 py-2.5 text-xs font-medium text-primary transition-colors',
                  activeIndex === filteredOptions.length ? 'bg-primary/15' : 'hover:bg-muted/70',
                )}
              >
                <Plus className="h-3.5 w-3.5 shrink-0" />
                <span>{customOptionLabel}</span>
              </li>
            )}
          </ul>

          {footerNote && (
            <div className="border-t border-border bg-muted/40 px-3 py-1.5 text-[10px] text-muted-foreground">
              {footerNote}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
