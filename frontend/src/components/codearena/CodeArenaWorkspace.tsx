import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  AlertCircle,
  ArrowRight,
  Bookmark,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock,
  Code2,
  Eye,
  Lightbulb,
  RotateCcw,
  Save,
  Search,
  ShieldAlert,
  Sparkles,
} from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { useAuth } from '@/hooks/useAuth';
import { parseApiError } from '@/lib/apiErrors';
import {
  fetchCodeArenaProblemDetail,
  fetchCodeArenaProblems,
  fetchCodeArenaProgress,
  fetchCodeArenaRecommendations,
  updateCodeArenaProgress,
} from '@/services/twinService';
import type { CodeArenaExample, CodingProblem } from '@/types/modules';

const DRAFT_STORAGE_PREFIX = 'kharizent_codearena_draft_';
const STATE_STORAGE_PREFIX = 'kharizent_codearena_state_';

type SortOption =
  | 'recommended'
  | 'title_asc'
  | 'difficulty_asc'
  | 'difficulty_desc'
  | 'topic'
  | 'recent';

interface StoredViewState {
  problemId?: string;
  q?: string;
  difficulty?: 'All' | 'Easy' | 'Medium' | 'Hard';
  topic?: string;
  status?: string;
  bookmarkedOnly?: boolean;
  sort?: SortOption;
  page?: number;
}

function difficultyBadgeVariant(diff: string): 'success' | 'warning' | 'danger' | 'neutral' {
  if (diff === 'Easy') return 'success';
  if (diff === 'Medium') return 'warning';
  if (diff === 'Hard') return 'danger';
  return 'neutral';
}

function statusBadge(status: string): { label: string; variant: 'success' | 'info' | 'warning' | 'neutral' } {
  if (status === 'system_verified') return { label: 'System-Verified', variant: 'success' };
  if (status === 'self_completed') return { label: 'Self-Completed', variant: 'info' };
  if (status === 'attempted') return { label: 'Attempted', variant: 'warning' };
  return { label: 'Unattempted', variant: 'neutral' };
}

function readStoredState(key: string): StoredViewState {
  if (typeof window === 'undefined') return {};
  try {
    const raw = window.localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as StoredViewState) : {};
  } catch {
    return {};
  }
}

export function CodeArenaWorkspace() {
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();

  const userScope = user?.id || 'anon';
  const stateStorageKey = `${STATE_STORAGE_PREFIX}${userScope}`;
  const draftKeyFor = (problemId: string) => `${DRAFT_STORAGE_PREFIX}${userScope}_${problemId}`;

  const savedView = useMemo(() => readStoredState(stateStorageKey), [stateStorageKey]);

  const initialDifficulty = (searchParams.get('difficulty') ||
    savedView.difficulty ||
    'All') as 'All' | 'Easy' | 'Medium' | 'Hard';
  const initialSort = (searchParams.get('sort') ||
    savedView.sort ||
    'recommended') as SortOption;
  const initialPageRaw = Number(searchParams.get('page') || savedView.page || 1);
  const initialPage = Number.isFinite(initialPageRaw) && initialPageRaw >= 1 ? initialPageRaw : 1;

  const [searchText, setSearchText] = useState(searchParams.get('q') ?? savedView.q ?? '');
  const [difficulty, setDifficulty] = useState<'All' | 'Easy' | 'Medium' | 'Hard'>(
    ['All', 'Easy', 'Medium', 'Hard'].includes(initialDifficulty) ? initialDifficulty : 'All',
  );
  const [topic, setTopic] = useState(searchParams.get('topic') || savedView.topic || 'All');
  const [statusFilter, setStatusFilter] = useState(
    searchParams.get('status') || savedView.status || 'All',
  );
  const [bookmarkedOnly, setBookmarkedOnly] = useState(
    searchParams.get('bookmarked') === '1' ||
      (searchParams.get('bookmarked') === null && Boolean(savedView.bookmarkedOnly)),
  );
  const [sortBy, setSortBy] = useState<SortOption>(
    ['recommended', 'title_asc', 'difficulty_asc', 'difficulty_desc', 'topic', 'recent'].includes(
      initialSort,
    )
      ? initialSort
      : 'recommended',
  );
  const [page, setPage] = useState(initialPage);
  const [selectedProblemId, setSelectedProblemId] = useState(
    searchParams.get('problem') || savedView.problemId || '',
  );

  const [draftCode, setDraftCode] = useState('');
  const [savedDraftBaseline, setSavedDraftBaseline] = useState('');
  const [notes, setNotes] = useState('');
  const [hintsShown, setHintsShown] = useState(0);
  const [showSolution, setShowSolution] = useState(false);
  const [saveToast, setSaveToast] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [missingProblemNotice, setMissingProblemNotice] = useState<string | null>(null);
  const [switchDraftNotice, setSwitchDraftNotice] = useState<string | null>(null);

  const lastLoadedProblemId = useRef<string | null>(null);

  // Sync URL query params + user-scoped localStorage whenever view state changes
  useEffect(() => {
    const nextState: StoredViewState = {
      problemId: selectedProblemId || undefined,
      q: searchText || undefined,
      difficulty: difficulty !== 'All' ? difficulty : undefined,
      topic: topic !== 'All' ? topic : undefined,
      status: statusFilter !== 'All' ? statusFilter : undefined,
      bookmarkedOnly: bookmarkedOnly || undefined,
      sort: sortBy !== 'recommended' ? sortBy : undefined,
      page: page > 1 ? page : undefined,
    };
    try {
      window.localStorage.setItem(stateStorageKey, JSON.stringify(nextState));
    } catch {
      // ignore quota errors
    }

    const nextParams = new URLSearchParams(searchParams);
    nextParams.set('tab', 'codearena');
    const setOrDel = (k: string, v: string | undefined) => {
      if (v) nextParams.set(k, v);
      else nextParams.delete(k);
    };
    setOrDel('problem', selectedProblemId || undefined);
    setOrDel('q', searchText.trim() || undefined);
    setOrDel('difficulty', difficulty !== 'All' ? difficulty : undefined);
    setOrDel('topic', topic !== 'All' ? topic : undefined);
    setOrDel('status', statusFilter !== 'All' ? statusFilter : undefined);
    setOrDel('bookmarked', bookmarkedOnly ? '1' : undefined);
    setOrDel('sort', sortBy !== 'recommended' ? sortBy : undefined);
    setOrDel('page', page > 1 ? String(page) : undefined);

    if (nextParams.toString() !== searchParams.toString()) {
      setSearchParams(nextParams, { replace: true });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedProblemId, searchText, difficulty, topic, statusFilter, bookmarkedOnly, sortBy, page]);

  // Honor external URL navigation (e.g. clicking a CodeArena Practice chip from PathForge)
  useEffect(() => {
    const urlProblem = searchParams.get('problem');
    if (urlProblem && urlProblem !== selectedProblemId) {
      setSelectedProblemId(urlProblem);
    }
    const urlTopic = searchParams.get('topic');
    if (urlTopic && urlTopic !== topic) {
      setTopic(urlTopic);
      setPage(1);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams]);

  const catalogQuery = useQuery({
    queryKey: [
      'codearena-problems',
      userScope,
      searchText,
      difficulty,
      topic,
      statusFilter,
      bookmarkedOnly,
      sortBy,
      page,
    ],
    queryFn: () =>
      fetchCodeArenaProblems({
        q: searchText.trim() || undefined,
        difficulty: difficulty !== 'All' ? difficulty : undefined,
        topic: topic !== 'All' ? topic : undefined,
        status: statusFilter !== 'All' ? statusFilter : undefined,
        bookmarked_only: bookmarkedOnly || undefined,
        sort: sortBy,
        page,
        page_size: 12,
      }),
  });

  const progressQuery = useQuery({
    queryKey: ['codearena-progress', userScope],
    queryFn: fetchCodeArenaProgress,
  });

  const recsQuery = useQuery({
    queryKey: ['codearena-recommendations', userScope],
    queryFn: () => fetchCodeArenaRecommendations(4),
  });

  const problems = useMemo(() => catalogQuery.data?.problems ?? [], [catalogQuery.data?.problems]);
  const resolvedId = selectedProblemId || problems[0]?.id || '';

  const detailQuery = useQuery({
    queryKey: ['codearena-problem-detail', userScope, resolvedId],
    queryFn: () => fetchCodeArenaProblemDetail(resolvedId),
    enabled: Boolean(resolvedId),
    retry: false,
  });

  // Handle invalid or deleted problem IDs gracefully instead of leaving a broken empty pane
  useEffect(() => {
    if (detailQuery.isError && selectedProblemId) {
      setMissingProblemNotice(
        `Problem "${selectedProblemId}" was not found or is no longer available. Showing the catalog instead.`,
      );
      setSelectedProblemId(problems[0]?.id ?? '');
    }
  }, [detailQuery.isError, selectedProblemId, problems]);

  const activeProblem: CodingProblem | undefined =
    detailQuery.data?.problem ?? problems.find((p) => p.id === resolvedId);

  // Persist URL/selectedProblemId when auto-selecting the first problem
  useEffect(() => {
    if (!selectedProblemId && activeProblem?.id && !detailQuery.isError) {
      setSelectedProblemId(activeProblem.id);
    }
  }, [selectedProblemId, activeProblem?.id, detailQuery.isError]);

  // Hydrate editor ONLY when switching to a different problem (never overwrite edits during refetch)
  useEffect(() => {
    if (!activeProblem) return;
    if (lastLoadedProblemId.current === activeProblem.id) {
      // Sync authoritative server progress fields without clobbering unsaved editor code
      setHintsShown((prev) => Math.max(prev, activeProblem.user_progress?.hints_revealed ?? 0));
      return;
    }
    lastLoadedProblemId.current = activeProblem.id;
    const localKey = draftKeyFor(activeProblem.id);
    const localDraft = typeof window !== 'undefined' ? window.localStorage.getItem(localKey) : null;
    const serverDraft = activeProblem.user_progress?.draft_code ?? activeProblem.starter_code;
    setDraftCode(localDraft ?? serverDraft);
    setSavedDraftBaseline(serverDraft);
    setNotes(activeProblem.user_progress?.notes ?? '');
    setHintsShown(activeProblem.user_progress?.hints_revealed ?? 0);
    setShowSolution(false);
    setSaveToast(null);
    setSaveError(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeProblem?.id, activeProblem?.user_progress?.hints_revealed]);

  const saveMutation = useMutation({
    mutationFn: (payload: Parameters<typeof updateCodeArenaProgress>[1]) => {
      if (!activeProblem) {
        return Promise.reject(new Error('No problem selected.'));
      }
      return updateCodeArenaProgress(activeProblem.id, payload);
    },
    onMutate: () => {
      setSaveError(null);
    },
    onSuccess: (res, vars) => {
      const targetId = activeProblem?.id;
      if (targetId && res.progress) {
        // Immediately patch detail cache with authoritative server response to prevent stale races
        queryClient.setQueryData(
          ['codearena-problem-detail', userScope, targetId],
          (old: { execution_enabled: boolean; execution_limitation_notice: string; problem: CodingProblem } | undefined) =>
            old
              ? {
                  ...old,
                  problem: {
                    ...old.problem,
                    user_progress: {
                      ...old.problem.user_progress,
                      ...res.progress,
                      grants_verified_competency: false,
                    },
                  },
                }
              : old,
        );
      }

      if (vars.draft_code !== undefined && targetId) {
        setSavedDraftBaseline(vars.draft_code);
        try {
          window.localStorage.setItem(draftKeyFor(targetId), vars.draft_code);
        } catch {
          // ignore storage quota
        }
      }

      if (res.status_preserved) {
        setSaveToast('Progress saved (existing Self-Completed status preserved).');
      } else if (vars.status === 'self_completed') {
        setSaveToast(
          'Marked Self-Completed (Practice Only — does not grant verified ProofVault competency).',
        );
      } else if (vars.increment_revision) {
        setSaveToast(`Revision logged (total: ${res.progress?.revision_count ?? 1}).`);
      } else if (vars.bookmarked !== undefined) {
        setSaveToast(vars.bookmarked ? 'Added to bookmarks.' : 'Removed from bookmarks.');
      } else if (vars.hints_revealed !== undefined) {
        setSaveToast(`Hint ${vars.hints_revealed} revealed and recorded.`);
      } else if (vars.viewed_solution) {
        setSaveToast('Reference solution view recorded.');
      } else {
        setSaveToast('Draft & notes saved to your profile.');
      }

      void queryClient.invalidateQueries({ queryKey: ['codearena-progress', userScope] });
      void queryClient.invalidateQueries({ queryKey: ['codearena-problems', userScope] });
      void queryClient.invalidateQueries({ queryKey: ['codearena-recommendations', userScope] });
    },
    onError: (err) => {
      setSaveToast(null);
      setSaveError(parseApiError(err, 'Could not save CodeArena progress. Please retry.').message);
    },
  });

  const selectProblem = (id: string) => {
    if (id === selectedProblemId) return;
    if (activeProblem && draftCode !== savedDraftBaseline) {
      try {
        window.localStorage.setItem(draftKeyFor(activeProblem.id), draftCode);
      } catch {
        // ignore quota
      }
      setSwitchDraftNotice(
        `Unsaved draft for "${activeProblem.title}" was preserved locally in your browser.`,
      );
    } else {
      setSwitchDraftNotice(null);
    }
    setMissingProblemNotice(null);
    setSelectedProblemId(id);
  };

  const summary = catalogQuery.data?.catalog_summary;
  const progSummary = progressQuery.data;

  const handleDraftChange = (val: string) => {
    setDraftCode(val);
    if (activeProblem) {
      try {
        window.localStorage.setItem(draftKeyFor(activeProblem.id), val);
      } catch {
        // ignore quota error
      }
    }
  };

  const handleRevealHint = () => {
    if (!activeProblem) return;
    const nextCount = Math.min(activeProblem.hints.length, hintsShown + 1);
    setHintsShown(nextCount);
    saveMutation.mutate({ hints_revealed: nextCount, action_label: `hint_revealed:${nextCount}` });
  };

  const handleToggleSolution = () => {
    if (!activeProblem) return;
    const next = !showSolution;
    setShowSolution(next);
    if (next && !activeProblem.user_progress?.viewed_solution) {
      saveMutation.mutate({ viewed_solution: true, action_label: 'viewed_solution' });
    }
  };

  const activeProg = activeProblem?.user_progress;
  const currentStatus = activeProg?.status ?? 'unattempted';
  const isCompletedOrVerified =
    currentStatus === 'self_completed' || currentStatus === 'system_verified';
  const activeStatusBadge = statusBadge(currentStatus);
  const isDirtyDraft = Boolean(activeProblem && draftCode !== savedDraftBaseline);

  return (
    <div className="space-y-5">
      {/* Honest Execution Boundary Notice */}
      <div className="flex items-start gap-2.5 rounded-lg border border-amber-500/35 bg-amber-500/5 px-4 py-3 text-xs">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
        <div className="space-y-1">
          <div>
            <strong>Practice-Only Workspace (No Host Code Execution): </strong>
            {catalogQuery.data?.execution_limitation_notice ??
              'Server-side Python execution is disabled for safety because no isolated sandbox is attached.'}
          </div>
          {summary && (
            <div className="text-[11px] text-muted-foreground">
              Validated Catalog: <strong>{summary.total_validated_problems}</strong> original distinct
              problems across <strong>{summary.topics_count}</strong> topics (Easy:{' '}
              {summary.difficulty_counts.Easy} • Medium: {summary.difficulty_counts.Medium} • Hard:{' '}
              {summary.difficulty_counts.Hard}). Extensible bulk import supported via{' '}
              <code className="font-mono">scripts/import_codearena_problems.py</code>.
            </div>
          )}
        </div>
      </div>

      {missingProblemNotice && (
        <div
          role="status"
          className="flex items-center justify-between gap-2 rounded-md border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs text-foreground"
        >
          <span>{missingProblemNotice}</span>
          <button
            type="button"
            onClick={() => setMissingProblemNotice(null)}
            className="text-[11px] font-medium underline"
          >
            Dismiss
          </button>
        </div>
      )}

      {switchDraftNotice && (
        <div
          role="status"
          className="flex items-center justify-between gap-2 rounded-md border border-sky-500/35 bg-sky-500/10 px-3 py-2 text-xs text-foreground"
        >
          <span>{switchDraftNotice}</span>
          <button
            type="button"
            onClick={() => setSwitchDraftNotice(null)}
            className="text-[11px] font-medium underline"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Practice KPI Strip */}
      <div className="grid gap-3 grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 text-xs">
        <div className="rounded-lg border border-border bg-card p-3">
          <div className="text-[11px] text-muted-foreground">Catalog Problems</div>
          <div className="mt-1 font-mono text-lg font-bold">
            {summary?.total_validated_problems ?? catalogQuery.data?.total_catalog_count ?? 0}
          </div>
        </div>
        <div className="rounded-lg border border-border bg-card p-3">
          <div className="text-[11px] text-muted-foreground">Attempted</div>
          <div className="mt-1 font-mono text-lg font-bold text-amber-600 dark:text-amber-400">
            {progSummary?.attempted_count ?? 0}
          </div>
        </div>
        <div className="rounded-lg border border-border bg-card p-3">
          <div className="text-[11px] text-muted-foreground">Self-Completed</div>
          <div className="mt-1 font-mono text-lg font-bold text-sky-600 dark:text-sky-400">
            {progSummary?.self_completed_count ?? 0}
          </div>
        </div>
        <div className="rounded-lg border border-border bg-card p-3">
          <div className="text-[11px] text-muted-foreground">System-Verified</div>
          <div className="mt-1 font-mono text-lg font-bold text-emerald-600 dark:text-emerald-400">
            {progSummary?.system_verified_count ?? 0}
          </div>
          <div className="text-[10px] text-muted-foreground">Requires isolated judge</div>
        </div>
        <div className="rounded-lg border border-border bg-card p-3">
          <div className="text-[11px] text-muted-foreground">Bookmarked / Revisions</div>
          <div className="mt-1 font-mono text-lg font-bold">
            {progSummary?.bookmarked_count ?? 0} / {progSummary?.total_revisions ?? 0}
          </div>
        </div>
      </div>

      {/* Personalized Digital Twin Skill Gap Recommendations */}
      {((recsQuery.data?.recommendations?.length ?? 0) > 0 ||
        (recsQuery.data?.non_coding_gap_suggestions?.length ?? 0) > 0) && (
        <Card className="border-primary/25 bg-primary/5">
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-1.5 text-xs font-semibold">
              <Sparkles className="h-3.5 w-3.5 text-primary" />
              Recommended Practice Aligned to Coding Competencies
            </CardTitle>
            <CardDescription className="text-[11px]">
              Practice supports skill preparation only — verify competency through Technical
              Assessments or InterviewLab.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-2.5 text-xs">
            {(recsQuery.data?.recommendations?.length ?? 0) > 0 && (
              <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
                {recsQuery.data!.recommendations.map((rec) => (
                  <button
                    key={rec.problem_id}
                    type="button"
                    onClick={() => selectProblem(rec.problem_id)}
                    className="rounded-md border border-border bg-card p-2.5 text-left transition-colors hover:border-primary/50"
                  >
                    <div className="flex items-center justify-between gap-1.5">
                      <span className="truncate font-semibold text-foreground">{rec.title}</span>
                      <Badge variant={difficultyBadgeVariant(rec.difficulty)}>{rec.difficulty}</Badge>
                    </div>
                    <div className="mt-1 text-[10px] text-muted-foreground">{rec.topic}</div>
                    <div className="mt-1 line-clamp-2 text-[10px] text-primary">{rec.reason}</div>
                  </button>
                ))}
              </div>
            )}

            {(recsQuery.data?.non_coding_gap_suggestions?.length ?? 0) > 0 && (
              <div className="flex flex-wrap items-center gap-2 border-t border-border/60 pt-2 text-[11px]">
                <span className="font-medium text-muted-foreground">
                  Non-algorithmic gaps (use PathForge / Assessments):
                </span>
                {recsQuery.data!.non_coding_gap_suggestions!.map((item) => (
                  <Link
                    key={item.skill_id}
                    to={item.action_url}
                    className="inline-flex items-center gap-1 rounded border border-border bg-card px-2 py-0.5 text-foreground hover:border-primary/50"
                  >
                    {item.skill_name} ({item.current_verified}%/{item.required_level}%)
                    <ArrowRight className="h-3 w-3 text-primary" />
                  </Link>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Search & Filters */}
      <Card>
        <CardContent className="grid gap-2.5 p-3.5 text-xs sm:grid-cols-2 lg:grid-cols-6">
          <div className="relative lg:col-span-2">
            <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-muted-foreground" />
            <input
              type="text"
              value={searchText}
              onChange={(e) => {
                setSearchText(e.target.value);
                setPage(1);
              }}
              placeholder="Search title, topic, keyword, or ID..."
              aria-label="Search CodeArena problems"
              className="h-8 w-full rounded-md border border-input bg-background pl-8 pr-2.5 text-xs"
            />
          </div>

          <select
            aria-label="Filter by difficulty"
            value={difficulty}
            onChange={(e) => {
              setDifficulty(e.target.value as 'All' | 'Easy' | 'Medium' | 'Hard');
              setPage(1);
            }}
            className="h-8 rounded-md border border-input bg-background px-2"
          >
            <option value="All">All Difficulties</option>
            <option value="Easy">Easy ({summary?.difficulty_counts.Easy ?? 34})</option>
            <option value="Medium">Medium ({summary?.difficulty_counts.Medium ?? 34})</option>
            <option value="Hard">Hard ({summary?.difficulty_counts.Hard ?? 34})</option>
          </select>

          <select
            aria-label="Filter by topic"
            value={topic}
            onChange={(e) => {
              setTopic(e.target.value);
              setPage(1);
            }}
            className="h-8 rounded-md border border-input bg-background px-2"
          >
            <option value="All">All 17 Topics</option>
            {(catalogQuery.data?.topics ?? []).map((t) => (
              <option key={t} value={t}>
                {t} ({summary?.topic_counts?.[t] ?? 0})
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            className="h-8 rounded-md border border-input bg-background px-2"
          >
            <option value="All">All Statuses</option>
            <option value="unattempted">Unattempted</option>
            <option value="attempted">Attempted</option>
            <option value="self_completed">Self-Completed</option>
            <option value="system_verified">System-Verified</option>
          </select>

          <select
            aria-label="Sort problems"
            value={sortBy}
            onChange={(e) => {
              setSortBy(e.target.value as SortOption);
              setPage(1);
            }}
            className="h-8 rounded-md border border-input bg-background px-2"
          >
            <option value="recommended">Sort: Recommended</option>
            <option value="difficulty_asc">Sort: Easy → Hard</option>
            <option value="difficulty_desc">Sort: Hard → Easy</option>
            <option value="topic">Sort: Topic</option>
            <option value="title_asc">Sort: Title (A–Z)</option>
            <option value="recent">Sort: Recently Practiced</option>
          </select>

          <div className="flex items-center justify-between gap-2 sm:col-span-2 lg:col-span-6 pt-1">
            <label className="inline-flex items-center gap-1.5 text-[11px] font-medium text-muted-foreground">
              <input
                type="checkbox"
                checked={bookmarkedOnly}
                onChange={(e) => {
                  setBookmarkedOnly(e.target.checked);
                  setPage(1);
                }}
                className="accent-primary"
              />
              Bookmarked only
            </label>
            <span className="text-[11px] text-muted-foreground">
              Showing <strong>{problems.length}</strong> of{' '}
              <strong>{catalogQuery.data?.filtered_count ?? 0}</strong> matching problems (
              {catalogQuery.data?.total_catalog_count ?? 0} total)
            </span>
          </div>
        </CardContent>
      </Card>

      {/* Problem Catalog List + Practice Workbench */}
      <div className="grid gap-5 lg:grid-cols-12">
        <Card className="lg:col-span-4 h-fit">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Problem Catalog</CardTitle>
            <CardDescription className="text-[11px]">
              Select a problem to inspect specs, hints, complexity &amp; draft workspace.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-xs">
            {catalogQuery.isLoading ? (
              <p className="py-6 text-center text-muted-foreground">Loading problems...</p>
            ) : problems.length === 0 ? (
              <p className="py-6 text-center text-muted-foreground">
                No problems match your current search or filters.
              </p>
            ) : (
              problems.map((prob) => {
                const isSelected = activeProblem?.id === prob.id;
                const st = statusBadge(prob.user_progress?.status ?? 'unattempted');
                return (
                  <button
                    key={prob.id}
                    type="button"
                    onClick={() => selectProblem(prob.id)}
                    className={`w-full rounded-md border p-2.5 text-left transition-colors ${
                      isSelected
                        ? 'border-primary bg-primary/10'
                        : 'border-border hover:bg-muted/40'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span className="font-semibold text-foreground leading-snug">
                        {prob.user_progress?.bookmarked && (
                          <Bookmark className="mr-1 inline h-3 w-3 fill-amber-500 text-amber-500" />
                        )}
                        {prob.title}
                      </span>
                      <Badge variant={difficultyBadgeVariant(prob.difficulty)}>{prob.difficulty}</Badge>
                    </div>
                    <div className="mt-1 flex flex-wrap items-center justify-between gap-1 text-[10px] text-muted-foreground">
                      <span>
                        {prob.id} • {prob.topic}
                      </span>
                      {prob.user_progress?.status && prob.user_progress.status !== 'unattempted' && (
                        <Badge variant={st.variant}>{st.label}</Badge>
                      )}
                    </div>
                  </button>
                );
              })
            )}

            {/* Pagination */}
            {(catalogQuery.data?.total_pages ?? 1) > 1 && (
              <div className="flex items-center justify-between border-t border-border pt-2.5 text-[11px]">
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="h-7 px-2 text-[11px]"
                >
                  <ChevronLeft className="h-3.5 w-3.5" />
                  Prev
                </Button>
                <span className="font-mono text-muted-foreground">
                  Page {catalogQuery.data?.page ?? page} / {catalogQuery.data?.total_pages ?? 1}
                </span>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={page >= (catalogQuery.data?.total_pages ?? 1)}
                  onClick={() => setPage((p) => p + 1)}
                  className="h-7 px-2 text-[11px]"
                >
                  Next
                  <ChevronRight className="h-3.5 w-3.5" />
                </Button>
              </div>
            )}
          </CardContent>
        </Card>

        {activeProblem && (
          <Card className="lg:col-span-8">
            <CardHeader className="pb-3">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="space-y-1">
                  <CardTitle className="flex flex-wrap items-center gap-2 text-base">
                    <Code2 className="h-4 w-4 text-primary" />
                    <span>{activeProblem.title}</span>
                  </CardTitle>
                  <CardDescription className="flex flex-wrap items-center gap-1.5 text-[11px]">
                    <span className="font-mono">{activeProblem.id}</span>
                    <span>•</span>
                    <span>{activeProblem.topic}</span>
                    <span>•</span>
                    <Badge variant={difficultyBadgeVariant(activeProblem.difficulty)}>
                      {activeProblem.difficulty}
                    </Badge>
                    <Badge variant={activeStatusBadge.variant}>{activeStatusBadge.label}</Badge>
                    {activeProg?.revision_count ? (
                      <Badge variant="neutral">Revisions: {activeProg.revision_count}</Badge>
                    ) : null}
                  </CardDescription>
                </div>

                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={saveMutation.isPending}
                  onClick={() => saveMutation.mutate({ bookmarked: !activeProg?.bookmarked })}
                  className="h-7 text-xs"
                >
                  <Bookmark
                    className={`h-3.5 w-3.5 ${activeProg?.bookmarked ? 'fill-amber-500 text-amber-500' : ''}`}
                  />
                  {activeProg?.bookmarked ? 'Bookmarked' : 'Bookmark'}
                </Button>
              </div>
            </CardHeader>

            <CardContent className="space-y-4 text-xs">
              <p className="text-sm leading-relaxed text-foreground">
                {activeProblem.problem_statement}
              </p>

              {(activeProblem.tags?.length ?? 0) > 0 && (
                <div className="flex flex-wrap gap-1">
                  {activeProblem.tags!.map((tag) => (
                    <Badge key={tag} variant="neutral">
                      #{tag}
                    </Badge>
                  ))}
                </div>
              )}

              {/* Examples */}
              <div className="space-y-2">
                <div className="font-semibold">Examples &amp; Expected Outputs</div>
                {activeProblem.examples.map((ex, i) => {
                  const obj: CodeArenaExample | null = typeof ex === 'string' ? null : ex;
                  return (
                    <div
                      key={i}
                      className="rounded-md border border-border bg-muted/40 p-2.5 font-mono text-[11px] space-y-1"
                    >
                      {obj ? (
                        <>
                          <div>
                            <span className="text-muted-foreground">Input:</span> {obj.input}
                          </div>
                          <div>
                            <span className="text-muted-foreground">Output:</span>{' '}
                            <strong className="text-foreground">{obj.output}</strong>
                          </div>
                          {obj.explanation && (
                            <div className="font-sans text-[11px] text-muted-foreground">
                              {obj.explanation}
                            </div>
                          )}
                        </>
                      ) : (
                        <div>{String(ex)}</div>
                      )}
                    </div>
                  );
                })}
              </div>

              {/* Constraints */}
              <div>
                <div className="mb-1 font-semibold">Constraints</div>
                <ul className="list-disc pl-4 space-y-0.5 text-muted-foreground">
                  {activeProblem.constraints.map((c, i) => (
                    <li key={i}>{c}</li>
                  ))}
                </ul>
              </div>

              {/* Editable Python Practice Workspace */}
              <div className="space-y-2 rounded-lg border border-border bg-muted/20 p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold text-foreground">
                    Editable Python Workspace (Draft Persisted Locally &amp; to DB — Practice Only)
                    {isDirtyDraft && (
                      <span className="ml-2 text-[10px] font-normal text-amber-600 dark:text-amber-400">
                        Unsaved edits
                      </span>
                    )}
                  </span>
                  <div className="flex flex-wrap gap-1.5">
                    <Button
                      type="button"
                      size="sm"
                      variant="ghost"
                      onClick={() => handleDraftChange(activeProblem.starter_code)}
                      className="h-6 px-2 text-[11px]"
                    >
                      <RotateCcw className="h-3 w-3" />
                      Reset Stub
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      disabled={saveMutation.isPending}
                      onClick={() =>
                        // Omit status so Save Draft never downgrades Self-Completed -> Attempted
                        saveMutation.mutate({
                          draft_code: draftCode,
                          notes,
                        })
                      }
                      className="h-6 px-2 text-[11px]"
                    >
                      <Save className="h-3 w-3" />
                      {saveMutation.isPending ? 'Saving...' : 'Save Draft'}
                    </Button>
                  </div>
                </div>
                <textarea
                  aria-label="Python practice code editor"
                  rows={10}
                  value={draftCode}
                  onChange={(e) => handleDraftChange(e.target.value)}
                  spellCheck={false}
                  className="w-full rounded-md border border-border bg-navy-950 p-3 font-mono text-[11px] leading-relaxed text-slate-100 focus:outline-none focus:ring-1 focus:ring-primary"
                />

                <div className="space-y-1">
                  <label
                    htmlFor="codearenaNotes"
                    className="text-[11px] font-medium text-muted-foreground"
                  >
                    Personal Revision Notes
                  </label>
                  <textarea
                    id="codearenaNotes"
                    rows={2}
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Edge cases, pattern reminders, complexity observations..."
                    className="w-full rounded-md border border-input bg-background p-2 text-[11px]"
                  />
                </div>

                <div className="flex flex-wrap items-center gap-2 pt-1">
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    disabled={saveMutation.isPending || isCompletedOrVerified}
                    onClick={() =>
                      saveMutation.mutate({
                        draft_code: draftCode,
                        notes,
                        status: 'attempted',
                      })
                    }
                    className="h-7 text-[11px]"
                  >
                    Mark Attempted
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant={currentStatus === 'self_completed' ? 'default' : 'outline'}
                    disabled={saveMutation.isPending || currentStatus === 'system_verified'}
                    onClick={() =>
                      saveMutation.mutate({
                        draft_code: draftCode,
                        notes,
                        status: 'self_completed',
                      })
                    }
                    className="h-7 text-[11px]"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    {currentStatus === 'self_completed'
                      ? 'Self-Completed (Practice Only)'
                      : 'Mark Self-Completed (Not Verified)'}
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    disabled={saveMutation.isPending}
                    onClick={() =>
                      saveMutation.mutate({
                        increment_revision: true,
                        notes,
                      })
                    }
                    className="h-7 text-[11px]"
                  >
                    <Clock className="h-3.5 w-3.5" />
                    Log Revision +1
                  </Button>
                </div>

                {saveError && (
                  <div
                    role="alert"
                    className="flex items-start gap-1.5 rounded border border-red-500/40 bg-red-500/10 px-2.5 py-1.5 text-[11px] text-red-700 dark:text-red-300"
                  >
                    <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                    <span>{saveError}</span>
                  </div>
                )}

                {saveToast && (
                  <div
                    role="status"
                    className="rounded border border-emerald-500/35 bg-emerald-500/10 px-2.5 py-1.5 text-[11px] text-emerald-700 dark:text-emerald-300"
                  >
                    {saveToast}
                  </div>
                )}
              </div>

              {/* Progressive Hints */}
              <div className="space-y-2 rounded-md border border-border p-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="flex items-center gap-1.5 font-semibold">
                    <Lightbulb className="h-3.5 w-3.5 text-amber-500" />
                    Progressive Hints ({hintsShown}/{activeProblem.hints.length})
                  </span>
                  {hintsShown < activeProblem.hints.length && (
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      disabled={saveMutation.isPending}
                      onClick={handleRevealHint}
                      className="h-6 px-2 text-[11px]"
                    >
                      Reveal Next Hint
                    </Button>
                  )}
                </div>
                {hintsShown > 0 ? (
                  <ol className="list-decimal space-y-1 pl-4 text-muted-foreground">
                    {activeProblem.hints.slice(0, hintsShown).map((hint, idx) => (
                      <li key={idx}>{hint}</li>
                    ))}
                  </ol>
                ) : (
                  <p className="text-[11px] text-muted-foreground">
                    Try designing your approach first, then reveal hints one at a time.
                  </p>
                )}
              </div>

              {/* Reference Solution & Complexity */}
              <div className="space-y-2 rounded-md border border-border p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold">Reference Solution &amp; Complexity Analysis</span>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={handleToggleSolution}
                    className="h-6 px-2 text-[11px]"
                  >
                    <Eye className="h-3 w-3" />
                    {showSolution ? 'Hide Solution' : 'Show Reference Solution'}
                  </Button>
                </div>
                {showSolution ? (
                  <div className="space-y-2">
                    <div className="flex flex-wrap gap-2 text-[11px]">
                      {activeProblem.time_complexity && (
                        <Badge variant="info">Time: {activeProblem.time_complexity}</Badge>
                      )}
                      {activeProblem.space_complexity && (
                        <Badge variant="info">Space: {activeProblem.space_complexity}</Badge>
                      )}
                    </div>
                    <p className="text-muted-foreground">{activeProblem.solution_explanation}</p>
                    {activeProblem.reference_solution && (
                      <pre className="overflow-x-auto rounded-md border border-border bg-navy-950 p-3 font-mono text-[11px] text-slate-100">
                        {activeProblem.reference_solution}
                      </pre>
                    )}
                    <p className="text-[10px] text-muted-foreground">
                      Viewing the solution is recorded for honest revision tracking and never grants
                      verified ProofVault competency.
                    </p>
                  </div>
                ) : (
                  <p className="text-[11px] text-muted-foreground">
                    Hidden to encourage active recall. Click &ldquo;Show Reference Solution&rdquo;
                    when ready to compare approaches and complexity.
                  </p>
                )}
              </div>

              {/* Recent Practice Activity */}
              {(activeProg?.history?.length ?? 0) > 0 && (
                <div className="rounded-md border border-border bg-muted/20 p-2.5 text-[11px]">
                  <div className="font-semibold mb-1">Recent Activity on This Problem</div>
                  <div className="flex flex-wrap gap-2 text-muted-foreground">
                    {activeProg!
                      .history!.slice(-5)
                      .reverse()
                      .map((h, i) => (
                        <span key={i} className="rounded border border-border bg-card px-2 py-0.5">
                          {h.event.replace(/_/g, ' ')} •{' '}
                          {new Date(h.timestamp).toLocaleDateString()}
                        </span>
                      ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        )}
      </div>

      {/* Global Recent Practice History */}
      {(progSummary?.recent_history?.length ?? 0) > 0 && (
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Recent CodeArena Practice History</CardTitle>
          </CardHeader>
          <CardContent className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3 text-xs">
            {progSummary!.recent_history.slice(0, 6).map((h) => {
              const sb = statusBadge(h.status);
              return (
                <button
                  key={h.problem_id}
                  type="button"
                  onClick={() => selectProblem(h.problem_id)}
                  className="flex items-center justify-between gap-2 rounded border border-border p-2.5 text-left hover:bg-muted/40"
                >
                  <div className="min-w-0">
                    <div className="truncate font-semibold">{h.problem_title}</div>
                    <div className="text-[10px] text-muted-foreground">
                      {h.topic} • {h.difficulty} • Rev {h.revision_count ?? 0}
                    </div>
                  </div>
                  <Badge variant={sb.variant}>{sb.label}</Badge>
                </button>
              );
            })}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
