import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, Clock, RefreshCw, XCircle } from 'lucide-react';
import { CodeArenaWorkspace } from '@/components/codearena/CodeArenaWorkspace';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { parseApiError } from '@/lib/apiErrors';
import {
  fetchAssessmentBank,
  fetchAssessmentHistory,
  submitAssessmentAttempt,
} from '@/services/twinService';
import type { AssessmentSubmissionResponse } from '@/types/modules';

export function AssessmentsPage() {
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const tabParam = searchParams.get('tab');
  const activeTab: 'technical' | 'apticore' | 'codearena' =
    tabParam === 'apticore' || tabParam === 'codearena' ? tabParam : 'technical';
  const setActiveTab = (tab: 'technical' | 'apticore' | 'codearena') => {
    setSearchParams({ tab });
  };
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [result, setResult] = useState<AssessmentSubmissionResponse | null>(null);

  const bankQuery = useQuery({
    queryKey: ['assessment-bank', activeTab],
    queryFn: () =>
      fetchAssessmentBank(activeTab === 'apticore' ? 'apticore' : 'technical'),
    enabled: activeTab !== 'codearena',
  });

  const historyQuery = useQuery({
    queryKey: ['assessment-history'],
    queryFn: fetchAssessmentHistory,
  });

  useEffect(() => {
    setAnswers({});
    setResult(null);
    setElapsedSeconds(0);
  }, [activeTab]);

  useEffect(() => {
    if (activeTab === 'codearena' || result) return;
    const timer = window.setInterval(() => setElapsedSeconds((s) => s + 1), 1000);
    return () => window.clearInterval(timer);
  }, [activeTab, result]);

  const submitMutation = useMutation({
    mutationFn: submitAssessmentAttempt,
    onSuccess: (res) => {
      setResult(res);
      void queryClient.invalidateQueries({ queryKey: ['assessment-history'] });
      void queryClient.invalidateQueries({ queryKey: ['my-live-twin'] });
      void queryClient.invalidateQueries({ queryKey: ['my-evidence'] });
      void queryClient.invalidateQueries({ queryKey: ['my-dashboard-state'] });
      void queryClient.invalidateQueries({ queryKey: ['growthpulse'] });
      void queryClient.invalidateQueries({ queryKey: ['my-twin-history'] });
      void queryClient.invalidateQueries({ queryKey: ['pathforge-roadmap'] });
      void queryClient.invalidateQueries({ queryKey: ['rolesync-history'] });
    },
  });

  const handleSubmit = () => {
    if (Object.keys(answers).length === 0) return;
    submitMutation.mutate({
      track: activeTab === 'apticore' ? 'apticore' : 'technical',
      answers,
      duration_seconds: Math.max(1, elapsedSeconds),
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight">
            AptiCore, Technical Assessments & CodeArena
          </h1>
          <p className="mt-1 text-xs text-muted-foreground sm:text-sm">
            Assessment results automatically record verified <strong>Assessment-supported</strong>{' '}
            evidence into ProofVault and recalculate your Kharizent Twin.
          </p>
        </div>

        <div className="inline-flex rounded-md border border-border bg-muted/50 p-1">
          <Button
            type="button"
            size="sm"
            variant={activeTab === 'technical' ? 'default' : 'ghost'}
            onClick={() => setActiveTab('technical')}
            className="h-7 text-xs"
          >
            Technical Bank
          </Button>
          <Button
            type="button"
            size="sm"
            variant={activeTab === 'apticore' ? 'default' : 'ghost'}
            onClick={() => setActiveTab('apticore')}
            className="h-7 text-xs"
          >
            AptiCore
          </Button>
          <Button
            type="button"
            size="sm"
            variant={activeTab === 'codearena' ? 'default' : 'ghost'}
            onClick={() => setActiveTab('codearena')}
            className="h-7 text-xs"
          >
            CodeArena
          </Button>
        </div>
      </div>

      {activeTab !== 'codearena' ? (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-8">
            <div className="flex items-center justify-between rounded-md border border-border bg-card px-4 py-2.5 text-xs">
              <span>
                Track: <strong>{activeTab === 'apticore' ? 'AptiCore' : 'Technical'}</strong> (
                {bankQuery.data?.count ?? 0} validated questions)
              </span>
              <span className="inline-flex items-center gap-1 font-mono text-primary">
                <Clock className="h-3.5 w-3.5" />
                {elapsedSeconds}s
              </span>
            </div>

            {result ? (
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <CardTitle>
                      Assessment Result: {result.attempt.accuracy_pct}% ({result.attempt.correct_count}/
                      {result.attempt.total_questions})
                    </CardTitle>
                    <Badge variant="success">ProofVault Updated</Badge>
                  </div>
                  <CardDescription>
                    Evidence recorded: {result.proofvault_updated.join(', ')}
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-3 text-xs">
                  {result.attempt.domain_breakdown && (
                    <div className="rounded-md border border-border bg-muted/20 p-3 space-y-1.5">
                      <div className="font-semibold text-foreground">
                        AptiCore Domain Breakdown (Feeds Readiness Aptitude Pillar)
                      </div>
                      <div className="flex flex-wrap gap-2">
                        {Object.entries(result.attempt.domain_breakdown).map(([domain, stats]) => (
                          <Badge key={domain} variant="neutral">
                            {domain.charAt(0).toUpperCase() + domain.slice(1)}: {stats.accuracy_pct}% ({stats.correct}/{stats.total})
                          </Badge>
                        ))}
                      </div>
                    </div>
                  )}
                  {result.review.map((item) => (
                    <div key={item.question_id} className="rounded-md border border-border p-3">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold">{item.topic}</span>
                        {item.is_correct ? (
                          <span className="inline-flex items-center gap-1 text-emerald-600">
                            <CheckCircle2 className="h-3.5 w-3.5" /> Correct
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-red-600">
                            <XCircle className="h-3.5 w-3.5" /> Incorrect
                          </span>
                        )}
                      </div>
                      <p className="mt-1 text-muted-foreground">{item.explanation}</p>
                    </div>
                  ))}
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      setAnswers({});
                      setResult(null);
                      setElapsedSeconds(0);
                    }}
                  >
                    Retake Diagnostic
                  </Button>
                </CardContent>
              </Card>
            ) : (
              <div className="space-y-4">
                {(bankQuery.data?.questions ?? []).map((q, idx) => (
                  <Card key={q.id}>
                    <CardContent className="space-y-3 p-4 text-xs">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-[11px] text-primary">
                          Q{idx + 1} • {q.topic}
                        </span>
                        <Badge variant="neutral">{q.difficulty}</Badge>
                      </div>
                      <p className="text-sm font-medium text-foreground">{q.question}</p>
                      <div className="grid gap-2 sm:grid-cols-2">
                        {q.options.map((opt, optIdx) => {
                          const selected = answers[q.id] === optIdx;
                          return (
                            <button
                              key={optIdx}
                              type="button"
                              onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: optIdx }))}
                              className={`rounded-md border p-2.5 text-left transition-colors ${
                                selected
                                  ? 'border-primary bg-primary/10 font-medium text-foreground'
                                  : 'border-border bg-background hover:bg-muted/50'
                              }`}
                            >
                              {opt}
                            </button>
                          );
                        })}
                      </div>
                    </CardContent>
                  </Card>
                ))}

                {submitMutation.isError && (
                  <div
                    role="alert"
                    className="flex flex-col gap-2 rounded-md border border-red-500/35 bg-red-500/10 p-3 text-xs text-red-700 dark:text-red-300"
                  >
                    <span>
                      {parseApiError(submitMutation.error, 'Could not submit assessment.').message}
                    </span>
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={handleSubmit}
                      className="h-7 self-start text-xs"
                    >
                      <RefreshCw className="h-3 w-3" />
                      Retry Submit (Answers Preserved)
                    </Button>
                  </div>
                )}

                <Button
                  type="button"
                  onClick={handleSubmit}
                  disabled={Object.keys(answers).length === 0 || submitMutation.isPending}
                >
                  {submitMutation.isPending
                    ? 'Grading & Updating ProofVault...'
                    : `Submit Answers (${Object.keys(answers).length} answered)`}
                </Button>
              </div>
            )}
          </div>

          <Card className="h-fit lg:col-span-4">
            <CardHeader>
              <CardTitle className="text-sm">Recent Assessment History</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-xs">
              {(historyQuery.data ?? []).length === 0 ? (
                <p className="text-muted-foreground">No assessments submitted yet.</p>
              ) : (
                (historyQuery.data ?? []).slice(0, 8).map((item) => (
                  <div
                    key={item.id}
                    className="flex items-center justify-between rounded border border-border p-2.5"
                  >
                    <div>
                      <div className="font-semibold capitalize">{item.track}</div>
                      <div className="text-[11px] text-muted-foreground">
                        {item.correct_count}/{item.total_questions} correct
                      </div>
                    </div>
                    <Badge variant={item.accuracy_pct >= 70 ? 'success' : 'warning'}>
                      {item.accuracy_pct}%
                    </Badge>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
      ) : (
        <CodeArenaWorkspace />
      )}
    </div>
  );
}
