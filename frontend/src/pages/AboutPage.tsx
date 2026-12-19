import { Link } from 'react-router-dom';
import { ArrowRight, CheckCircle2, Compass, Cpu, Lock, Sliders } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

export function AboutPage() {
  return (
    <div className="mx-auto max-w-5xl space-y-10 px-4 py-12 sm:px-6 lg:px-8">
      <div className="space-y-3">
        <Badge variant="default">Methodology & Transparency</Badge>
        <h1 className="font-display text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
          About KHARIZENT AI
        </h1>
        <p className="max-w-3xl text-sm leading-relaxed text-muted-foreground sm:text-base">
          KHARIZENT AI is an Explainable Human Potential Intelligence and Adaptive Career Evolution
          System. Instead of treating resumes, skill quizzes, and interview practice as isolated
          checklists, every activity continuously refines your Personal Career Digital Twin.
        </p>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <CheckCircle2 className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
              Claimed vs. Verified Evidence
            </CardTitle>
            <CardDescription>Why resume keywords never inflate readiness scores.</CardDescription>
          </CardHeader>
          <CardContent className="text-xs leading-relaxed text-muted-foreground">
            Self-reported skills and resume mentions are preserved in your profile as baseline
            claims. Only verified evidence—from timed AptiCore or Technical assessments, ProofVault
            project submissions, or rubric-evaluated InterviewLab sessions—elevates your verified
            competency score.
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Sliders className="h-4 w-4 text-primary" />
              Deterministic Scoring + Explainable AI
            </CardTitle>
            <CardDescription>Transparent mathematics, zero fabricated numbers.</CardDescription>
          </CardHeader>
          <CardContent className="text-xs leading-relaxed text-muted-foreground">
            Role compatibility, GapMatrix priorities, NextMove rankings, and the Career Readiness
            Index are computed by transparent Python formulas. When you opt into AI processing,
            Gemini provides contextual writing advice, interview feedback, and copilot explanations
            grounded strictly in your real telemetry.
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Compass className="h-4 w-4 text-sky-600 dark:text-sky-400" />
              Readiness Weighting Assumptions
            </CardTitle>
            <CardDescription>Internal preparation indicator, not a hiring guarantee.</CardDescription>
          </CardHeader>
          <CardContent className="text-xs leading-relaxed text-muted-foreground">
            The Career Readiness Index combines Technical Competency (30%), Problem-Solving & Coding
            (25%), Aptitude (15%), Interview Performance (15%), Resume & Projects (10%), and Learning
            Progress (5%). Missing categories are excluded from normalization rather than penalized as
            zero performance, and overall scores are withheld when evidence is insufficient.
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Lock className="h-4 w-4 text-amber-600 dark:text-amber-400" />
              Privacy & Non-Mutating Sandboxes
            </CardTitle>
            <CardDescription>Control over your data and safe what-if exploration.</CardDescription>
          </CardHeader>
          <CardContent className="text-xs leading-relaxed text-muted-foreground">
            FutureLab lets you simulate hypothetical skill gains without altering your persisted
            competency records. Passwords use Argon2id hashing, sessions rotate securely, and AI
            processing remains strictly opt-in from your profile preferences.
          </CardContent>
        </Card>
      </div>

      <Card className="bg-navy-900 text-slate-100 border-navy-700">
        <CardContent className="flex flex-col items-start justify-between gap-4 p-6 sm:flex-row sm:items-center">
          <div className="space-y-1">
            <div className="flex items-center gap-2 font-display text-lg font-semibold">
              <Cpu className="h-5 w-5 text-indigo-400" />
              Ready to decode your career potential?
            </div>
            <p className="text-xs text-slate-300">
              Create your private Career Digital Twin or explore an interactive sample workspace first.
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <Button asChild variant="secondary" size="sm">
              <Link to="/demo">Explore Demo</Link>
            </Button>
            <Button asChild size="sm">
              <Link to="/register">
                Build My Career Twin
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
