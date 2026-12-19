import { useState, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  AlertCircle,
  Bot,
  Check,
  Copy,
  Download,
  FileText,
  MessageSquare,
  Plus,
  RefreshCw,
  Send,
  TrendingUp,
} from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { parseApiError } from '@/lib/apiErrors';
import {
  askCareerCopilot,
  clearCopilotHistory,
  downloadTwinReportMarkdown,
  downloadTwinReportPdf,
  fetchCareerCatalog,
  fetchCopilotHistory,
  fetchGrowthPulse,
  fetchInterviewHistory,
  startInterviewSession,
  submitInterviewAnswer,
} from '@/services/twinService';
import type { InterviewSession } from '@/types/modules';

const SUGGESTED_COPILOT_QUESTIONS = [
  'How is my readiness score calculated?',
  'What are my top 3 skill gaps?',
  'Give me a personalized learning plan',
  'Top 5 career roles matching my Twin',
  'Which skills are verified vs unverified claims?',
  'How did I perform on assessments and interviews?',
  'Do my projects or resume verify my skills?',
];

function renderFormattedInline(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={idx} className="font-semibold text-foreground">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith('*') && part.endsWith('*')) {
      return <em key={idx}>{part.slice(1, -1)}</em>;
    }
    return <span key={idx}>{part}</span>;
  });
}

function FormattedCopilotText({ text }: { text: string }) {
  const lines = text.split('\n');
  return (
    <div className="space-y-1.5 leading-relaxed text-foreground">
      {lines.map((rawLine, idx) => {
        const line = rawLine.trim();
        if (!line) return <div key={idx} className="h-1" />;
        if (line.startsWith('### ')) {
          return (
            <h4 key={idx} className="pt-1 text-xs font-bold tracking-tight text-foreground">
              {line.slice(4)}
            </h4>
          );
        }
        if (line.startsWith('- ')) {
          return (
            <div key={idx} className="flex gap-1.5 pl-2">
              <span className="text-primary">•</span>
              <span className="min-w-0 flex-1">{renderFormattedInline(line.slice(2))}</span>
            </div>
          );
        }
        if (/^\d+\.\s+/.test(line)) {
          return (
            <div key={idx} className="pl-2">
              {renderFormattedInline(line)}
            </div>
          );
        }
        return (
          <p key={idx} className="text-foreground/95">
            {renderFormattedInline(line)}
          </p>
        );
      })}
    </div>
  );
}

export function InterviewAndIntelligencePage() {
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const rawTab = searchParams.get('tab');
  const activeTab: 'growthpulse' | 'interview' | 'copilot' | 'reports' =
    rawTab === 'interview' || rawTab === 'copilot' || rawTab === 'reports'
      ? rawTab
      : 'growthpulse';
  const [interviewType, setInterviewType] = useState<'technical' | 'behavioral' | 'hr'>('technical');
  const [roleSlug, setRoleSlug] = useState('backend-engineer');
  const [activeSession, setActiveSession] = useState<InterviewSession | null>(null);
  const [qIndex, setQIndex] = useState(0);
  const [answerText, setAnswerText] = useState('');
  const [lastEval, setLastEval] = useState<Record<string, unknown> | null>(null);

  const [copilotInput, setCopilotInput] = useState('');
  const [lastCopilotQuestion, setLastCopilotQuestion] = useState('');
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [reportDownloading, setReportDownloading] = useState<'pdf' | 'md' | null>(null);
  const [reportError, setReportError] = useState<string | null>(null);

  const rolesQuery = useQuery({
    queryKey: ['career-catalog-roles'],
    queryFn: fetchCareerCatalog,
  });

  const growthQuery = useQuery({
    queryKey: ['growthpulse'],
    queryFn: fetchGrowthPulse,
  });

  const interviewHistoryQuery = useQuery({
    queryKey: ['interview-history'],
    queryFn: fetchInterviewHistory,
  });

  const copilotHistoryQuery = useQuery({
    queryKey: ['copilot-history'],
    queryFn: () => fetchCopilotHistory(),
    enabled: activeTab === 'copilot',
  });

  const startMutation = useMutation({
    mutationFn: startInterviewSession,
    onSuccess: (session) => {
      setActiveSession(session);
      setQIndex(0);
      setAnswerText('');
      setLastEval(null);
    },
  });

  const answerMutation = useMutation({
    mutationFn: (payload: { sessionId: string; question_index: number; answer_text: string }) =>
      submitInterviewAnswer(payload.sessionId, {
        question_index: payload.question_index,
        answer_text: payload.answer_text,
      }),
    onSuccess: (res) => {
      setLastEval(res.evaluation);
      setAnswerText('');
      void queryClient.invalidateQueries({ queryKey: ['interview-history'] });
      void queryClient.invalidateQueries({ queryKey: ['growthpulse'] });
      void queryClient.invalidateQueries({ queryKey: ['my-live-twin'] });
    },
  });

  const copilotMutation = useMutation({
    mutationFn: (q: string) => askCareerCopilot(q),
    onSuccess: () => {
      setCopilotInput('');
      void queryClient.invalidateQueries({ queryKey: ['copilot-history'] });
    },
  });

  const clearCopilotMutation = useMutation({
    mutationFn: () => clearCopilotHistory(),
    onSuccess: () => {
      setLastCopilotQuestion('');
      void queryClient.invalidateQueries({ queryKey: ['copilot-history'] });
    },
  });

  const handleSubmitAnswer = (e: FormEvent) => {
    e.preventDefault();
    if (!activeSession || answerText.trim().length < 15) return;
    answerMutation.mutate({
      sessionId: activeSession.id,
      question_index: qIndex,
      answer_text: answerText.trim(),
    });
  };

  const handleCopilotSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (copilotInput.trim().length < 3) return;
    const question = copilotInput.trim();
    setLastCopilotQuestion(question);
    copilotMutation.mutate(question);
  };

  const handleAskSuggestion = (question: string) => {
    setLastCopilotQuestion(question);
    copilotMutation.mutate(question);
  };

  const handleCopyReply = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId((prev) => (prev === id ? null : prev)), 2000);
    } catch {
      // Clipboard API may be unavailable in restricted contexts
    }
  };

  const handleDownloadReport = async () => {
    setReportError(null);
    setReportDownloading('md');
    try {
      const md = await downloadTwinReportMarkdown();
      const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'kharizent_twin_report.md';
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setReportError(parseApiError(err, 'Could not download Markdown report.').message);
    } finally {
      setReportDownloading(null);
    }
  };

  const handleDownloadPdf = async () => {
    setReportError(null);
    setReportDownloading('pdf');
    try {
      const blob = await downloadTwinReportPdf();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'kharizent_twin_report.pdf';
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setReportError(parseApiError(err, 'Could not generate PDF report.').message);
    } finally {
      setReportDownloading(null);
    }
  };

  const gp = growthQuery.data;
  const chartData = (gp?.components ?? []).map((c) => ({
    name: c.label.split(' ')[0],
    score: c.score,
    weight: c.weight_pct,
    statusLabel: c.score === null ? 'Missing (No Data)' : c.score === 0 ? '0% (Measured)' : `${c.score}%`,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight">
            {activeTab === 'interview'
              ? 'InterviewLab — Adaptive Mock Interviews'
              : activeTab === 'copilot'
                ? 'Career Copilot'
                : activeTab === 'reports'
                  ? 'Career Intelligence Reports'
                  : 'GrowthPulse — Performance & Readiness'}
          </h1>
          <p className="mt-1 text-xs text-muted-foreground sm:text-sm">
            Rubric-based mock interviews, weighted Career Readiness analytics, grounded guidance, and
            exportable PDF reports.
          </p>
        </div>

        <div className="inline-flex flex-wrap rounded-md border border-border bg-muted/50 p-1">
          {(
            [
              { id: 'growthpulse', label: 'GrowthPulse' },
              { id: 'interview', label: 'InterviewLab' },
              { id: 'copilot', label: 'Career Copilot' },
              { id: 'reports', label: 'Reports' },
            ] as const
          ).map((t) => (
            <Button
              key={t.id}
              type="button"
              size="sm"
              variant={activeTab === t.id ? 'default' : 'ghost'}
              onClick={() => setSearchParams({ tab: t.id })}
              className="h-7 text-xs"
            >
              {t.label}
            </Button>
          ))}
        </div>
      </div>

      {activeTab === 'reports' && (
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <CardTitle className="flex items-center gap-2 text-base">
                  <FileText className="h-4 w-4 text-primary" />
                  Career Intelligence Reports (.PDF &amp; .MD)
                </CardTitle>
                <CardDescription>
                  Publication-grade executive dossier generated directly from your live Twin, ProofVault,
                  Assessments, InterviewLab, PathForge roadmap, and Twin Evolution Replay.
                </CardDescription>
              </div>
              {gp && (
                <Badge variant={gp.sufficient_for_overall_score ? 'success' : 'warning'}>
                  Readiness: {gp.overall_readiness_index !== null ? `${gp.overall_readiness_index}%` : 'Withheld'} • Pillar Cov: {gp.evidence_coverage_pct}%
                </Badge>
              )}
            </div>
          </CardHeader>
          <CardContent className="space-y-4 text-xs">
            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
              {[
                'Executive Summary & Coverage Metrics',
                'Potential DNA Radar Chart (Claimed vs. Verified)',
                'GrowthPulse Pillar Breakdown Chart',
                'Opportunity Radar Compatibility Chart',
                'GapMatrix Skill Gap Chart & Prerequisites',
                'PathForge Prioritized Learning Roadmap',
                'Assessment & AptiCore Domain History',
                'InterviewLab Rubric Performance',
                'Twin Evolution Replay Trend & Deltas',
                'Career Proof Portfolio (0% vs Verified Proof)',
              ].map((sec) => (
                <div key={sec} className="flex items-center gap-2 rounded border border-border bg-muted/20 px-3 py-2">
                  <Check className="h-3.5 w-3.5 shrink-0 text-emerald-600 dark:text-emerald-400" />
                  <span>{sec}</span>
                </div>
              ))}
            </div>

            {reportError && (
              <div role="alert" className="flex items-center gap-2 rounded border border-red-500/40 bg-red-500/10 px-3 py-2 text-red-600 dark:text-red-400">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{reportError}</span>
              </div>
            )}

            <div className="flex flex-wrap gap-3">
              <Button
                type="button"
                variant="default"
                size="sm"
                onClick={handleDownloadPdf}
                disabled={reportDownloading !== null}
              >
                <Download className="h-3.5 w-3.5" />
                {reportDownloading === 'pdf' ? 'Generating PDF Report...' : 'Download PDF Report (.pdf)'}
              </Button>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={handleDownloadReport}
                disabled={reportDownloading !== null}
              >
                <Download className="h-3.5 w-3.5" />
                {reportDownloading === 'md' ? 'Exporting Markdown...' : 'Download Markdown (.md)'}
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* GrowthPulse Readiness Section */}
      {activeTab === 'growthpulse' && gp && (
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <CardTitle className="flex items-center gap-2 text-base">
                  <TrendingUp className="h-4 w-4 text-primary" />
                  GrowthPulse — Career Readiness Index
                </CardTitle>
                <CardDescription>{gp.weights_assumption_note}</CardDescription>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant={gp.sufficient_for_overall_score ? 'success' : 'warning'}>
                  Pillar Cov: {gp.evidence_coverage_pct}%
                </Badge>
                {typeof gp.skill_verification_coverage_pct === 'number' && (
                  <Badge variant="info">
                    Role Skill Cov: {gp.skill_verification_coverage_pct}%
                  </Badge>
                )}
                <span className="rounded bg-primary/10 px-2.5 py-1 font-mono text-sm font-bold text-primary">
                  {gp.overall_readiness_index !== null
                    ? `${gp.overall_readiness_index}%`
                    : 'Withheld'}
                </span>
              </div>
            </div>
          </CardHeader>
          <CardContent className="grid gap-6 lg:grid-cols-12">
            <div className="h-60 lg:col-span-7">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip
                    formatter={(value: unknown) =>
                      value === null || value === undefined ? ['Missing (No Data)', 'Pillar Status'] : [`${value}%`, 'Measured Score']
                    }
                  />
                  <Bar dataKey="score" name="Component Score %" fill="#4F46E5" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="space-y-2 text-xs lg:col-span-5">
              {gp.components.map((c) => (
                <div
                  key={c.key}
                  className="rounded border border-border px-3 py-2 space-y-0.5"
                >
                  <div className="flex items-center justify-between">
                    <span>
                      {c.label}{' '}
                      <span className="font-mono text-[10px] text-muted-foreground">
                        ({c.weight_pct}%)
                      </span>
                    </span>
                    <span className="font-mono font-semibold">
                      {c.score !== null ? `${c.score}%` : 'Missing (No data)'}
                    </span>
                  </div>
                  {gp.pillar_notes?.[c.key] && (
                    <p className="text-[10px] leading-snug text-muted-foreground">
                      {gp.pillar_notes[c.key]}
                    </p>
                  )}
                </div>
              ))}
              {gp.apticore_domains && Object.keys(gp.apticore_domains).length > 0 && (
                <div className="rounded border border-border/80 bg-muted/20 p-2.5 space-y-1.5">
                  <div className="font-semibold text-foreground">
                    AptiCore Sub-Domains (Separated from Technical Communication)
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {Object.entries(gp.apticore_domains).map(([dom, stats]) => (
                      <Badge key={dom} variant="neutral">
                        {dom.charAt(0).toUpperCase() + dom.slice(1)}: {stats.accuracy_pct}% ({stats.correct}/{stats.total})
                      </Badge>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      )}

      {/* InterviewLab & Career Copilot */}
      {(activeTab === 'interview' || activeTab === 'copilot') && (
      <div className="grid gap-6">
        {activeTab === 'interview' && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <MessageSquare className="h-4 w-4 text-primary" />
              InterviewLab — Text Mock Interview
            </CardTitle>
            <CardDescription>
              Evaluated on 6 transparent rubric criteria (Technical correctness, Relevance,
              Completeness, Clarity, Structure, Examples). No facial or voice inference.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4 text-xs">
            <div className="flex flex-wrap items-center gap-2">
              <select
                value={interviewType}
                onChange={(e) =>
                  setInterviewType(e.target.value as 'technical' | 'behavioral' | 'hr')
                }
                className="h-8 rounded-md border border-input bg-background px-2.5"
              >
                <option value="technical">Technical</option>
                <option value="behavioral">Behavioral</option>
                <option value="hr">HR</option>
              </select>
              <select
                value={roleSlug}
                onChange={(e) => setRoleSlug(e.target.value)}
                className="h-8 rounded-md border border-input bg-background px-2.5"
              >
                {(rolesQuery.data?.roles ?? []).map((r) => (
                  <option key={r.slug} value={r.slug}>
                    {r.title}
                  </option>
                ))}
              </select>
              <Button
                type="button"
                size="sm"
                onClick={() => startMutation.mutate({ interview_type: interviewType, target_role_slug: roleSlug })}
                disabled={startMutation.isPending}
              >
                {startMutation.isPending ? 'Starting...' : 'Start New Interview'}
              </Button>
            </div>

            {activeSession && (
              <div className="space-y-3 rounded-md border border-border p-4">
                <div className="flex items-center justify-between">
                  <span className="font-mono font-semibold text-primary">
                    Question {qIndex + 1} of {activeSession.questions.length}
                  </span>
                  <Badge variant="neutral">{activeSession.target_role_title}</Badge>
                </div>
                <p className="text-sm font-medium text-foreground">
                  {activeSession.questions[qIndex]?.prompt}
                </p>

                <form onSubmit={handleSubmitAnswer} className="space-y-2.5">
                  <textarea
                    rows={4}
                    required
                    minLength={15}
                    value={answerText}
                    onChange={(e) => setAnswerText(e.target.value)}
                    placeholder="Write a structured response with a concrete example (minimum 15 characters)..."
                    className="w-full rounded-md border border-input bg-background p-2.5 text-xs"
                  />
                  {answerMutation.isError && (
                    <div role="alert" className="text-red-600 dark:text-red-400">
                      {parseApiError(answerMutation.error, 'Could not submit interview answer.').message}
                    </div>
                  )}
                  <div className="flex flex-wrap gap-2">
                    <Button type="submit" size="sm" disabled={answerMutation.isPending}>
                      {answerMutation.isPending ? 'Evaluating...' : 'Submit Answer'}
                    </Button>
                    {qIndex + 1 < activeSession.questions.length && (
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => {
                          setQIndex((i) => i + 1);
                          setLastEval(null);
                        }}
                      >
                        Next Question
                      </Button>
                    )}
                  </div>
                </form>

                {lastEval && (
                  <div className="space-y-2 rounded border border-primary/30 bg-primary/5 p-3">
                    <div className="flex items-center justify-between font-semibold">
                      <span>Rubric Score: {String(lastEval.overall_score)}%</span>
                      <Badge
                        variant={
                          lastEval.evaluation_mode === 'gemini_rubric'
                            ? 'info'
                            : lastEval.evaluation_mode === 'non_responsive_guard'
                              ? 'warning'
                              : 'neutral'
                        }
                      >
                        {lastEval.evaluation_mode === 'gemini_rubric'
                          ? 'Gemini AI Rubric'
                          : lastEval.evaluation_mode === 'non_responsive_guard'
                            ? 'Non-Substantive (0% — Not Verified)'
                            : 'Rule-Based Rubric'}
                      </Badge>
                    </div>
                    {Boolean(lastEval.ai_message) && (
                      <div className="flex items-start gap-1.5 rounded border border-amber-500/35 bg-amber-500/10 px-2.5 py-1.5 text-[11px] text-foreground">
                        <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600 dark:text-amber-400" />
                        <span>{String(lastEval.ai_message)}</span>
                      </div>
                    )}
                    {Boolean(lastEval.rubric && typeof lastEval.rubric === 'object') && (
                      <div className="grid gap-1.5 sm:grid-cols-2">
                        {Object.entries(lastEval.rubric as Record<string, number>).map(([k, val]) => {
                          const critFeedback =
                            (lastEval.criterion_feedback as Record<string, string> | undefined)?.[k];
                          return (
                            <div key={k} className="rounded border border-border/70 bg-background/70 px-2.5 py-1.5 text-[11px]">
                              <div className="flex justify-between font-medium">
                                <span className="capitalize">{k.replace(/_/g, ' ')}</span>
                                <span className="font-mono">{val}%</span>
                              </div>
                              {critFeedback && (
                                <p className="mt-0.5 text-[10px] text-muted-foreground">{critFeedback}</p>
                              )}
                            </div>
                          );
                        })}
                      </div>
                    )}
                    <p className="text-muted-foreground">{String(lastEval.improved_answer_tip)}</p>
                    <p className="text-[11px] text-foreground">
                      <strong>Follow-up:</strong> {String(lastEval.adaptive_followup_question)}
                    </p>
                  </div>
                )}
              </div>
            )}

            {(interviewHistoryQuery.data ?? []).length > 0 && (
              <div className="space-y-1.5 border-t border-border pt-3">
                <div className="font-semibold">Recent Sessions</div>
                {(interviewHistoryQuery.data ?? []).slice(0, 3).map((s) => (
                  <div key={s.id} className="flex justify-between rounded border border-border px-3 py-2">
                    <span>
                      {s.target_role_title} ({s.interview_type})
                    </span>
                    <span className="font-mono">
                      {s.overall_score !== null ? `${s.overall_score}%` : s.status}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
        )}

        {activeTab === 'copilot' && (
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <CardTitle className="flex items-center gap-2 text-base">
                  <Bot className="h-4 w-4 text-primary" />
                  Career Copilot (Grounded in Live Twin Telemetry)
                </CardTitle>
                <CardDescription>
                  Intent-aware assistant backed by ProofVault, GrowthPulse, GapMatrix, PathForge, and
                  Assessment history. Never fabricates scores or guarantees employment.
                </CardDescription>
              </div>
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={clearCopilotMutation.isPending || (copilotHistoryQuery.data?.messages.length ?? 0) === 0}
                onClick={() => clearCopilotMutation.mutate()}
              >
                <Plus className="h-3.5 w-3.5" />
                New Chat
              </Button>
            </div>
          </CardHeader>
          <CardContent className="space-y-4 text-xs">
            {/* Suggested Prompt Chips */}
            <div className="space-y-1.5">
              <div className="text-[11px] font-medium text-muted-foreground">Suggested Questions</div>
              <div className="flex flex-wrap gap-1.5">
                {SUGGESTED_COPILOT_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    disabled={copilotMutation.isPending}
                    onClick={() => handleAskSuggestion(q)}
                    className="rounded-full border border-border bg-muted/40 px-2.5 py-1 text-[11px] text-foreground transition-colors hover:border-primary/50 hover:bg-primary/10 disabled:opacity-50"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>

            {/* Persistent Conversation Thread */}
            <div className="max-h-[460px] space-y-3 overflow-y-auto rounded-lg border border-border bg-muted/15 p-3">
              {copilotHistoryQuery.isLoading ? (
                <p className="py-6 text-center text-muted-foreground">Loading conversation history...</p>
              ) : (copilotHistoryQuery.data?.messages.length ?? 0) === 0 && !copilotMutation.isPending ? (
                <div className="py-8 text-center text-muted-foreground">
                  Ask about readiness calculation, skill gaps, verified vs. claimed skills, role
                  compatibility, assessments, interview performance, or PathForge milestones.
                </div>
              ) : (
                (copilotHistoryQuery.data?.messages ?? []).map((item) => (
                  <div key={item.id} className="space-y-2">
                    {/* User Question Bubble */}
                    <div className="flex justify-end">
                      <div className="max-w-[85%] rounded-lg bg-primary px-3 py-2 text-primary-foreground">
                        <div className="font-medium">{item.question}</div>
                        <div className="mt-0.5 text-[10px] opacity-80">
                          {new Date(item.created_at).toLocaleTimeString()}
                        </div>
                      </div>
                    </div>

                    {/* Copilot Grounded Reply */}
                    <div className="space-y-2 rounded-lg border border-border bg-card p-3.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="font-semibold text-foreground">Career Copilot</span>
                          <Badge variant={item.mode === 'gemini_grounded' ? 'info' : 'neutral'}>
                            {item.mode === 'gemini_grounded'
                              ? 'Gemini AI Grounded'
                              : 'Deterministic Twin Engine'}
                          </Badge>
                          {(item.detected_intents ?? []).map((intent) => (
                            <Badge key={intent} variant="neutral">
                              {intent.replace(/_/g, ' ')}
                            </Badge>
                          ))}
                        </div>
                        <Button
                          type="button"
                          size="sm"
                          variant="ghost"
                          onClick={() => void handleCopyReply(item.id, item.reply.answer)}
                          className="h-6 px-2 text-[11px]"
                        >
                          {copiedId === item.id ? (
                            <>
                              <Check className="h-3 w-3 text-emerald-600" />
                              Copied
                            </>
                          ) : (
                            <>
                              <Copy className="h-3 w-3" />
                              Copy
                            </>
                          )}
                        </Button>
                      </div>

                      {item.ai_message && (
                        <div className="flex flex-wrap items-center justify-between gap-2 rounded border border-amber-500/35 bg-amber-500/10 px-2.5 py-1.5 text-[11px] text-foreground">
                          <div className="flex items-start gap-1.5">
                            <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600 dark:text-amber-400" />
                            <span>{item.ai_message}</span>
                          </div>
                          {item.ai_status !== 'consent_required' && (
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              disabled={copilotMutation.isPending}
                              onClick={() => handleAskSuggestion(item.question)}
                              className="h-6 px-2 text-[11px]"
                            >
                              <RefreshCw
                                className={`h-3 w-3 ${copilotMutation.isPending ? 'animate-spin' : ''}`}
                              />
                              Retry with AI
                            </Button>
                          )}
                        </div>
                      )}

                      <FormattedCopilotText text={item.reply.answer} />

                      {(item.reply.referenced_metrics ?? []).length > 0 && (
                        <div className="flex flex-wrap gap-1.5">
                          {item.reply.referenced_metrics.map((metric) => (
                            <Badge key={metric} variant="info">
                              {metric}
                            </Badge>
                          ))}
                        </div>
                      )}

                      <div className="rounded border border-border bg-muted/30 p-2.5">
                        <span className="font-semibold text-primary">Recommended Next Step: </span>
                        {item.reply.recommended_next_step}
                      </div>

                      {(item.suggested_links ?? []).length > 0 && (
                        <div className="flex flex-wrap gap-2 pt-0.5">
                          {(item.suggested_links ?? []).map((lnk) => (
                            <Link
                              key={lnk.to}
                              to={lnk.to}
                              className="font-medium text-primary hover:underline"
                            >
                              {lnk.label} →
                            </Link>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                ))
              )}
              {copilotMutation.isPending && (
                <div className="rounded-lg border border-primary/30 bg-primary/5 px-3 py-2.5 text-xs text-muted-foreground">
                  Evaluating live Career Twin telemetry for "{lastCopilotQuestion}"...
                </div>
              )}
            </div>

            {copilotMutation.isError && (
              <div role="alert" className="text-red-600 dark:text-red-400">
                {parseApiError(copilotMutation.error, 'Could not submit Copilot question.').message}
              </div>
            )}

            <form onSubmit={handleCopilotSubmit} className="flex gap-2">
              <input
                type="text"
                value={copilotInput}
                onChange={(e) => setCopilotInput(e.target.value)}
                placeholder="Ask about your readiness calculation, skill gaps, verified proof, or roadmap..."
                className="h-9 flex-1 rounded-md border border-input bg-background px-3 text-xs"
              />
              <Button
                type="submit"
                size="sm"
                disabled={copilotMutation.isPending || copilotInput.trim().length < 3}
              >
                <Send className="h-3.5 w-3.5" />
                {copilotMutation.isPending ? 'Thinking...' : 'Ask'}
              </Button>
            </form>
          </CardContent>
        </Card>
        )}
      </div>
      )}
    </div>
  );
}
