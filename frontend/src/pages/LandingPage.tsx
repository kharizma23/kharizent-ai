import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  ArrowRight,
  CheckCircle2,
  Compass,
  Cpu,
  FileSearch,
  FlaskConical,
  GitBranch,
  LineChart,
  Route,
  ShieldCheck,
  Target,
} from 'lucide-react';
import { PotentialDnaRadar } from '@/components/charts/PotentialDnaRadar';
import { SkillGenomePreview } from '@/components/charts/SkillGenomePreview';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { fetchTwinDemoPreview } from '@/services/apiClient';

const TWIN_STAGES = [
  {
    step: '01',
    title: 'Map Your Baseline',
    description:
      'Upload your resume or add self-reported skills to build an initial skill inventory without inflating unverified claims.',
  },
  {
    step: '02',
    title: 'Prove What You Know',
    description:
      'Complete AptiCore diagnostics, Technical Assessments, InterviewLab rounds, and ProofVault projects to earn verified skill evidence.',
  },
  {
    step: '03',
    title: 'Simulate Your Next Move',
    description:
      'Compare career paths in Opportunity Radar, inspect gaps in GapMatrix, and test hypothetical skill growth in FutureLab.',
  },
  {
    step: '04',
    title: 'Follow an Adaptive Roadmap',
    description:
      'PathForge and NextMove prioritize prerequisite-ready learning actions and continuously update your Twin as you grow.',
  },
];

const FEATURE_PILLARS = [
  {
    icon: Compass,
    title: 'Career Discovery & RoleSync',
    description:
      'Match your verified competencies against 15 curated engineering and analytics roles or paste any job description to pinpoint exact gaps.',
  },
  {
    icon: FileSearch,
    title: 'ResumeLens Intelligence',
    description:
      'Extract sections, skills, and clarity diagnostics from PDF or DOCX resumes while keeping claimed keywords distinct from proven skills.',
  },
  {
    icon: Route,
    title: 'PathForge & SkillGenome',
    description:
      'Visualize prerequisite dependencies in an interactive skill graph and follow a week-paced roadmap ordered by impact and effort.',
  },
  {
    icon: FlaskConical,
    title: 'FutureLab What-If Simulator',
    description:
      'Experiment with hypothetical proficiency upgrades before committing study hours—without altering your real competency history.',
  },
  {
    icon: Target,
    title: 'AptiCore, CodeArena & InterviewLab',
    description:
      'Build real proof through timed aptitude and technical diagnostics, Python problem-solving templates, and rubric-graded mock interviews.',
  },
  {
    icon: LineChart,
    title: 'GrowthPulse & Career Reports',
    description:
      'Track longitudinal competency snapshots, review your Career Readiness coverage, and export formatted PDF career reports.',
  },
];

export function LandingPage() {
  const [previewTab, setPreviewTab] = useState<'dna' | 'nextmove' | 'genome'>('dna');

  const demoQuery = useQuery({
    queryKey: ['twin-demo-preview'],
    queryFn: fetchTwinDemoPreview,
    staleTime: 60000,
  });

  const demo = demoQuery.data;

  return (
    <div className="space-y-20 pb-16">
      {/* Hero */}
      <section className="relative overflow-hidden border-b border-border bg-card/40">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-x-0 top-0 h-80 bg-[radial-gradient(ellipse_at_top,rgba(79,70,229,0.09),transparent_65%)]"
        />
        <div className="relative mx-auto max-w-7xl px-4 py-14 sm:px-6 sm:py-20 lg:px-8">
          <div className="mx-auto max-w-3xl text-center space-y-5">
            <div className="inline-flex items-center gap-2 rounded-full border border-border bg-card px-3 py-1 text-xs font-medium text-muted-foreground shadow-sm">
              <Cpu className="h-3.5 w-3.5 text-primary" />
              Personal Career Digital Twin
            </div>

            <div className="space-y-3">
              <h1 className="font-display text-4xl font-bold tracking-tight text-foreground sm:text-5xl lg:text-[3.5rem] lg:leading-[1.08]">
                Your potential. Decoded.
              </h1>
              <p className="font-display text-xl font-medium text-primary sm:text-2xl">
                Build the career you&apos;re capable of.
              </p>
              <p className="mx-auto max-w-2xl text-sm leading-relaxed text-muted-foreground sm:text-base">
                KHARIZENT AI transforms resumes, assessments, projects, and interview practice into a
                living, evidence-backed Career Digital Twin—so you always know where you stand, what
                is verified, and what to learn next.
              </p>
            </div>

            <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
              <Button asChild size="lg">
                <Link to="/register">
                  Build My Career Twin
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
              <Button asChild variant="outline" size="lg">
                <Link to="/demo">Explore Demo</Link>
              </Button>
            </div>
          </div>

          {/* Interactive Product Preview */}
          <div className="mx-auto mt-12 max-w-5xl rounded-xl border border-border bg-card shadow-lg">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-4 py-3 sm:px-6">
              <div className="flex items-center gap-2.5">
                <span className="font-display text-sm font-semibold text-foreground">
                  Kharizent Twin Workspace
                </span>
                <Badge variant="warning">Sample Preview Data</Badge>
              </div>
              <div className="inline-flex rounded-md border border-border bg-muted/50 p-0.5">
                <button
                  type="button"
                  onClick={() => setPreviewTab('dna')}
                  className={`rounded px-2.5 py-1 text-xs font-medium transition-colors ${
                    previewTab === 'dna'
                      ? 'bg-card text-foreground shadow-sm'
                      : 'text-muted-foreground hover:text-foreground'
                  }`}
                >
                  Potential DNA
                </button>
                <button
                  type="button"
                  onClick={() => setPreviewTab('nextmove')}
                  className={`rounded px-2.5 py-1 text-xs font-medium transition-colors ${
                    previewTab === 'nextmove'
                      ? 'bg-card text-foreground shadow-sm'
                      : 'text-muted-foreground hover:text-foreground'
                  }`}
                >
                  NextMove Queue
                </button>
                <button
                  type="button"
                  onClick={() => setPreviewTab('genome')}
                  className={`rounded px-2.5 py-1 text-xs font-medium transition-colors ${
                    previewTab === 'genome'
                      ? 'bg-card text-foreground shadow-sm'
                      : 'text-muted-foreground hover:text-foreground'
                  }`}
                >
                  SkillGenome
                </button>
              </div>
            </div>

            <div className="p-4 sm:p-6">
              {demoQuery.isLoading ? (
                <Skeleton className="h-80 w-full" />
              ) : !demo ? (
                <div className="py-12 text-center text-xs text-muted-foreground">
                  Interactive sample preview loads automatically when the backend service is active.{' '}
                  <Link to="/demo" className="font-medium text-primary hover:underline">
                    Open Demo Workspace
                  </Link>
                </div>
              ) : (
                <div className="space-y-5">
                  <div className="grid gap-3 sm:grid-cols-3">
                    <div className="rounded-lg border border-border bg-background/60 p-3.5">
                      <div className="text-[11px] text-muted-foreground">Sample Target Role</div>
                      <div className="mt-1 text-sm font-semibold text-foreground">
                        {demo.summary.target_role}
                      </div>
                    </div>
                    <div className="rounded-lg border border-border bg-background/60 p-3.5">
                      <div className="text-[11px] text-muted-foreground">Role Compatibility</div>
                      <div className="mt-1 font-mono text-xl font-bold text-primary">
                        {demo.summary.role_compatibility_score}%
                      </div>
                    </div>
                    <div className="rounded-lg border border-border bg-background/60 p-3.5">
                      <div className="text-[11px] text-muted-foreground">Verified Proof Share</div>
                      <div className="mt-1 font-mono text-xl font-bold text-emerald-600 dark:text-emerald-400">
                        {demo.summary.verified_skill_ratio}%
                      </div>
                    </div>
                  </div>

                  {previewTab === 'dna' && <PotentialDnaRadar axes={demo.potential_dna} />}

                  {previewTab === 'nextmove' && (
                    <div className="grid gap-3 md:grid-cols-2">
                      {demo.next_moves.slice(0, 4).map((move, idx) => (
                        <div
                          key={move.id}
                          className="rounded-lg border border-border bg-background/60 p-3.5 text-xs"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold text-foreground">
                              #{idx + 1} {move.action_title}
                            </span>
                            <Badge variant={move.prerequisites_met ? 'success' : 'warning'}>
                              {move.priority_score}
                            </Badge>
                          </div>
                          <p className="mt-1.5 text-muted-foreground">{move.rationale}</p>
                        </div>
                      ))}
                    </div>
                  )}

                  {previewTab === 'genome' && (
                    <SkillGenomePreview
                      nodes={demo.skill_genome_nodes}
                      edges={demo.skill_genome_edges}
                    />
                  )}

                  <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3 text-xs text-muted-foreground">
                    <span>
                      Showing synthetic sample profile for demonstration. Your personal Twin starts
                      from your own real profile and evidence.
                    </span>
                    <Link
                      to="/demo"
                      className="inline-flex items-center gap-1 font-medium text-primary hover:underline"
                    >
                      Open Full Demo
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Link>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* What is a Personal Career Digital Twin / How It Works */}
      <section id="how-it-works" className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center space-y-2">
          <Badge variant="neutral">How It Works</Badge>
          <h2 className="font-display text-2xl font-bold tracking-tight text-foreground sm:text-3xl">
            One Personal Career Digital Twin. Continuous clarity.
          </h2>
          <p className="text-sm text-muted-foreground">
            Every resume, test, and project feeds back into a living competency model that evolves
            alongside your preparation.
          </p>
        </div>

        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {TWIN_STAGES.map((stage) => (
            <Card key={stage.step} className="h-full">
              <CardHeader>
                <span className="font-mono text-xs font-semibold text-primary">
                  STEP {stage.step}
                </span>
                <CardTitle className="mt-1 text-base">{stage.title}</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-xs leading-relaxed text-muted-foreground">{stage.description}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      {/* Feature Pillars */}
      <section id="features" className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
          <div className="max-w-2xl space-y-2">
            <Badge variant="default">Capabilities</Badge>
            <h2 className="font-display text-2xl font-bold tracking-tight text-foreground sm:text-3xl">
              Everything you need to close skill gaps with proof
            </h2>
            <p className="text-sm text-muted-foreground">
              Built for students, graduates, and career switchers who want transparent answers
              rather than generic chatbot advice.
            </p>
          </div>
          <Button asChild variant="outline" size="sm">
            <Link to="/about">Read Scoring Methodology</Link>
          </Button>
        </div>

        <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURE_PILLARS.map((item) => {
            const Icon = item.icon;
            return (
              <Card key={item.title} className="transition-colors hover:border-primary/40">
                <CardHeader>
                  <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-border bg-primary/10 text-primary">
                    <Icon className="h-4 w-4" />
                  </div>
                  <CardTitle className="pt-2 text-base">{item.title}</CardTitle>
                </CardHeader>
                <CardContent>
                  <CardDescription className="text-xs leading-relaxed">
                    {item.description}
                  </CardDescription>
                </CardContent>
              </Card>
            );
          })}
        </div>
      </section>

      {/* Explainability Spotlight */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="rounded-xl border border-border bg-navy-900 p-8 text-slate-100 sm:p-10">
          <div className="grid gap-8 lg:grid-cols-12 lg:items-center">
            <div className="space-y-4 lg:col-span-7">
              <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-indigo-300">
                <ShieldCheck className="h-4 w-4" />
                Evidence-First Intelligence
              </div>
              <h2 className="font-display text-2xl font-bold tracking-tight sm:text-3xl">
                Know the difference between listing a skill and proving it.
              </h2>
              <p className="text-sm leading-relaxed text-slate-300">
                KHARIZENT AI separates self-reported and resume-mentioned skills from verified proof
                earned through assessments, projects, and structured interviews. Compatibility scores
                are calculated deterministically—never guessed by an LLM.
              </p>
              <div className="flex flex-wrap gap-3 pt-1">
                <Button asChild size="lg">
                  <Link to="/register">
                    Build My Career Twin
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
                <Button
                  asChild
                  variant="outline"
                  size="lg"
                  className="border-slate-600 bg-transparent text-slate-100 hover:bg-slate-800 hover:text-white"
                >
                  <Link to="/demo">Try Interactive Demo</Link>
                </Button>
              </div>
            </div>

            <div className="space-y-3 lg:col-span-5">
              <div className="flex items-start gap-3 rounded-lg border border-slate-700/80 bg-navy-800/80 p-4">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                <div className="text-xs">
                  <div className="font-semibold text-white">Verified ProofVault Ledger</div>
                  <p className="mt-0.5 text-slate-300">
                    Every score traces back to a specific assessment, project artifact, or interview
                    rubric.
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3 rounded-lg border border-slate-700/80 bg-navy-800/80 p-4">
                <GitBranch className="mt-0.5 h-4 w-4 shrink-0 text-indigo-400" />
                <div className="text-xs">
                  <div className="font-semibold text-white">Safe FutureLab Scenarios</div>
                  <p className="mt-0.5 text-slate-300">
                    Test how mastering SQL, FastAPI, or DSA shifts your fit across 15 career paths.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
