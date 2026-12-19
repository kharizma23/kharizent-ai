import { useEffect, useState, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, Database, HelpCircle, Moon, RefreshCw, Save, Server, Sliders, Sun, User } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { useTheme } from '@/hooks/useTheme';
import { parseApiError } from '@/lib/apiErrors';
import { fetchHealth, verifyAiConnectivity } from '@/services/apiClient';
import { apiClient } from '@/services/apiClient';
import { authHeader, fetchMyProfile } from '@/services/authService';
import { fetchCareerCatalog } from '@/services/twinService';
import type { LearningPreference } from '@/types/auth';

export function SettingsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const activeTab = (searchParams.get('tab') as 'profile' | 'preferences' | 'about') || 'profile';
  const { theme, toggleTheme } = useTheme();
  const queryClient = useQueryClient();

  const profileQuery = useQuery({
    queryKey: ['my-profile'],
    queryFn: fetchMyProfile,
  });

  const rolesQuery = useQuery({
    queryKey: ['career-catalog-roles'],
    queryFn: fetchCareerCatalog,
    staleTime: 300000,
  });

  const healthQuery = useQuery({
    queryKey: ['health'],
    queryFn: fetchHealth,
    enabled: activeTab === 'about',
  });

  const [country, setCountry] = useState('India');
  const [institution, setInstitution] = useState('');
  const [degree, setDegree] = useState('');
  const [branch, setBranch] = useState('');
  const [academicStatus, setAcademicStatus] = useState('4th / Final Year Student');
  const [graduationYear, setGraduationYear] = useState(2027);
  const [targetRoleSlug, setTargetRoleSlug] = useState('backend-engineer');
  const [interests, setInterests] = useState('');
  const [skills, setSkills] = useState('');
  const [customSkills, setCustomSkills] = useState('');
  const [weeklyHours, setWeeklyHours] = useState(10);
  const [learningPref, setLearningPref] = useState<LearningPreference>('balanced');
  const [aiConsent, setAiConsent] = useState(false);

  const [saving, setSaving] = useState(false);
  const [saveMessage, setSaveMessage] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [verifyingAi, setVerifyingAi] = useState(false);

  useEffect(() => {
    const p = profileQuery.data;
    if (!p) return;
    setCountry(p.country || 'India');
    setInstitution(p.institution || '');
    setDegree(p.degree || '');
    setBranch(p.branch_or_major || '');
    setAcademicStatus(p.academic_status || '4th / Final Year Student');
    setGraduationYear(p.graduation_year || 2027);
    setTargetRoleSlug(p.target_role_slug || 'backend-engineer');
    setInterests(p.career_interests.join(', '));
    setSkills(p.self_reported_skills.join(', '));
    setCustomSkills((p.custom_skills ?? []).join(', '));
    setWeeklyHours(p.weekly_learning_hours || 10);
    setLearningPref(p.learning_preference);
    setAiConsent(p.ai_processing_consent);
  }, [profileQuery.data]);

  const setTab = (tab: 'profile' | 'preferences' | 'about') => {
    setSearchParams({ tab });
    setSaveMessage(null);
    setSaveError(null);
  };

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSaveMessage(null);
    setSaveError(null);
    try {
      await apiClient.patch(
        '/profile/me',
        {
          country: country.trim() || undefined,
          institution: institution.trim() || undefined,
          degree: degree.trim() || undefined,
          branch_or_major: branch.trim() || undefined,
          academic_status: academicStatus.trim() || undefined,
          graduation_year: graduationYear,
          target_role_slug: targetRoleSlug,
          career_interests: interests
            .split(',')
            .map((s) => s.trim())
            .filter(Boolean),
          self_reported_skills: skills
            .split(',')
            .map((s) => s.trim())
            .filter(Boolean),
          custom_skills: customSkills
            .split(',')
            .map((s) => s.trim())
            .filter(Boolean),
          weekly_learning_hours: weeklyHours,
          learning_preference: learningPref,
          ai_processing_consent: aiConsent,
        },
        { headers: authHeader() },
      );
      setSaveMessage('Changes saved to your Career Digital Twin profile.');
      void queryClient.invalidateQueries({ queryKey: ['my-profile'] });
      void queryClient.invalidateQueries({ queryKey: ['my-live-twin'] });
      void queryClient.invalidateQueries({ queryKey: ['my-dashboard-state'] });
      void queryClient.invalidateQueries({ queryKey: ['pathforge-roadmap'] });
      void queryClient.invalidateQueries({ queryKey: ['growthpulse'] });
      void queryClient.invalidateQueries({ queryKey: ['codearena-recommendations'] });
      void queryClient.invalidateQueries({ queryKey: ['my-twin-history'] });
    } catch (err) {
      setSaveError(parseApiError(err, 'Could not update settings.').message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight">Settings</h1>
          <p className="mt-1 text-xs text-muted-foreground sm:text-sm">
            Manage your academic profile, learning rhythm, AI consent, and platform diagnostics.
          </p>
        </div>

        <div className="inline-flex rounded-md border border-border bg-muted/50 p-1">
          <Button
            type="button"
            size="sm"
            variant={activeTab === 'profile' ? 'default' : 'ghost'}
            onClick={() => setTab('profile')}
            className="h-7 text-xs"
          >
            <User className="h-3.5 w-3.5" />
            Profile
          </Button>
          <Button
            type="button"
            size="sm"
            variant={activeTab === 'preferences' ? 'default' : 'ghost'}
            onClick={() => setTab('preferences')}
            className="h-7 text-xs"
          >
            <Sliders className="h-3.5 w-3.5" />
            Preferences
          </Button>
          <Button
            type="button"
            size="sm"
            variant={activeTab === 'about' ? 'default' : 'ghost'}
            onClick={() => setTab('about')}
            className="h-7 text-xs"
          >
            <HelpCircle className="h-3.5 w-3.5" />
            Help & About
          </Button>
        </div>
      </div>

      {activeTab === 'profile' && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Academic & Career Profile</CardTitle>
            <CardDescription>
              Updates your Personal Career Digital Twin baseline and target career benchmark.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {profileQuery.isLoading ? (
              <Skeleton className="h-56 w-full" />
            ) : (
              <form onSubmit={handleSave} className="grid gap-4 text-xs sm:grid-cols-2">
                <div className="space-y-1">
                  <label htmlFor="setCountry" className="font-medium">
                    Country / Region
                  </label>
                  <input
                    id="setCountry"
                    value={country}
                    onChange={(e) => setCountry(e.target.value)}
                    className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <label htmlFor="setAcademicStatus" className="font-medium">
                    Academic / Career Stage
                  </label>
                  <input
                    id="setAcademicStatus"
                    value={academicStatus}
                    onChange={(e) => setAcademicStatus(e.target.value)}
                    className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                  />
                </div>
                <div className="space-y-1 sm:col-span-2">
                  <label htmlFor="setInst" className="font-medium">
                    Institution / University
                  </label>
                  <input
                    id="setInst"
                    value={institution}
                    onChange={(e) => setInstitution(e.target.value)}
                    className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <label htmlFor="setDeg" className="font-medium">
                    Degree
                  </label>
                  <input
                    id="setDeg"
                    value={degree}
                    onChange={(e) => setDegree(e.target.value)}
                    className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <label htmlFor="setBranch" className="font-medium">
                    Branch / Major
                  </label>
                  <input
                    id="setBranch"
                    value={branch}
                    onChange={(e) => setBranch(e.target.value)}
                    className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <label htmlFor="setRole" className="font-medium">
                    Primary Target Role
                  </label>
                  <select
                    id="setRole"
                    value={targetRoleSlug}
                    onChange={(e) => setTargetRoleSlug(e.target.value)}
                    className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                  >
                    {(rolesQuery.data?.roles ?? []).map((r) => (
                      <option key={r.slug} value={r.slug}>
                        {r.title}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-1">
                  <label htmlFor="setGrad" className="font-medium">
                    Graduation Year
                  </label>
                  <input
                    id="setGrad"
                    type="number"
                    min={2020}
                    max={2035}
                    value={graduationYear}
                    onChange={(e) => setGraduationYear(Number(e.target.value))}
                    className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                  />
                </div>
                <div className="space-y-1 sm:col-span-2">
                  <label htmlFor="setInterests" className="font-medium">
                    Career Interests (comma-separated)
                  </label>
                  <input
                    id="setInterests"
                    value={interests}
                    onChange={(e) => setInterests(e.target.value)}
                    className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                  />
                </div>
                <div className="space-y-1 sm:col-span-2">
                  <label htmlFor="setSkills" className="font-medium">
                    Self-Reported Catalog Skills (comma-separated)
                  </label>
                  <input
                    id="setSkills"
                    value={skills}
                    onChange={(e) => setSkills(e.target.value)}
                    className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                  />
                </div>
                <div className="space-y-1 sm:col-span-2">
                  <label htmlFor="setCustomSkills" className="font-medium">
                    Custom Unmapped Skills (comma-separated)
                  </label>
                  <input
                    id="setCustomSkills"
                    value={customSkills}
                    onChange={(e) => setCustomSkills(e.target.value)}
                    className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                  />
                </div>

                {saveError && <div className="sm:col-span-2 text-red-600">{saveError}</div>}
                {saveMessage && (
                  <div className="flex items-center gap-1.5 sm:col-span-2 text-emerald-600">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    {saveMessage}
                  </div>
                )}

                <div className="sm:col-span-2">
                  <Button type="submit" size="sm" disabled={saving}>
                    <Save className="h-3.5 w-3.5" />
                    {saving ? 'Saving...' : 'Save Profile'}
                  </Button>
                </div>
              </form>
            )}
          </CardContent>
        </Card>
      )}

      {activeTab === 'preferences' && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Learning, AI Consent & Appearance</CardTitle>
            <CardDescription>
              Control how PathForge schedules your study pace and whether Gemini synthesis is enabled.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6 text-xs">
            <div className="flex items-center justify-between rounded-md border border-border p-3.5">
              <div>
                <div className="font-semibold text-foreground">Interface Theme</div>
                <div className="text-muted-foreground">
                  Currently using {theme === 'dark' ? 'Dark' : 'Light'} mode.
                </div>
              </div>
              <Button type="button" variant="outline" size="sm" onClick={toggleTheme}>
                {theme === 'dark' ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
                Switch to {theme === 'dark' ? 'Light' : 'Dark'}
              </Button>
            </div>

            <form onSubmit={handleSave} className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1">
                  <label htmlFor="prefHours" className="font-medium">
                    Weekly Learning Availability (hours)
                  </label>
                  <input
                    id="prefHours"
                    type="number"
                    min={1}
                    max={80}
                    value={weeklyHours}
                    onChange={(e) => setWeeklyHours(Number(e.target.value))}
                    className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <label htmlFor="prefStyle" className="font-medium">
                    Learning Preference
                  </label>
                  <select
                    id="prefStyle"
                    value={learningPref}
                    onChange={(e) => setLearningPref(e.target.value as LearningPreference)}
                    className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                  >
                    <option value="balanced">Balanced (Theory + Projects + Practice)</option>
                    <option value="hands_on">Hands-On Coding & Diagnostics</option>
                    <option value="project_first">Portfolio Project-First</option>
                    <option value="structured_theory">Structured Fundamentals First</option>
                  </select>
                </div>
              </div>

              <label className="flex items-start gap-2.5 rounded-md border border-border p-3.5">
                <input
                  type="checkbox"
                  checked={aiConsent}
                  onChange={(e) => setAiConsent(e.target.checked)}
                  className="mt-0.5 h-4 w-4 accent-primary"
                />
                <span>
                  <strong>Enable Gemini AI Explanations:</strong> Allow KHARIZENT AI to generate
                  contextual advice in ResumeLens, InterviewLab, and Career Copilot from your
                  anonymized skill summary.
                </span>
              </label>

              {saveError && <div className="text-red-600">{saveError}</div>}
              {saveMessage && (
                <div className="flex items-center gap-1.5 text-emerald-600">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  {saveMessage}
                </div>
              )}

              <Button type="submit" size="sm" disabled={saving}>
                <Save className="h-3.5 w-3.5" />
                {saving ? 'Saving...' : 'Save Preferences'}
              </Button>
            </form>
          </CardContent>
        </Card>
      )}

      {activeTab === 'about' && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">
                About KHARIZENT AI & Scoring Methodology
              </CardTitle>
              <CardDescription>
                An Explainable Human Potential Intelligence and Adaptive Career Evolution System.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3 text-xs leading-relaxed text-muted-foreground">
              <p>
                <strong>Personal Career Digital Twin:</strong> All modules feed into a unified skill
                model separating unverified claims (self-reported, resume keywords, and manual
                projects/certifications) from verified proof (AptiCore, Technical Assessments, and
                InterviewLab evaluations).
              </p>
              <p>
                <strong>Readiness Index Assumptions:</strong> Technical Competency (30%), Problem
                Solving & Coding (25%), Aptitude (15%), Interview Performance (15%), Resume &
                Projects (10%), Learning Progress (5%). Missing categories are excluded from
                normalization rather than penalized as zero performance.
              </p>
              <div className="pt-1">
                <Link to="/demo" className="font-medium text-primary hover:underline">
                  Open Sample Interactive Demo →
                </Link>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="text-base">Service, Database &amp; AI Diagnostics</CardTitle>
                  <CardDescription>
                    Explicit database mode and non-secret AI service availability.
                  </CardDescription>
                </div>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => healthQuery.refetch()}
                  disabled={healthQuery.isFetching}
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${healthQuery.isFetching ? 'animate-spin' : ''}`} />
                  Check Status
                </Button>
              </div>
            </CardHeader>
            <CardContent className="grid gap-4 text-xs sm:grid-cols-3">
              <div className="rounded-md border border-border p-3.5 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="flex items-center gap-1.5 font-semibold">
                    <Server className="h-3.5 w-3.5 text-primary" /> Backend API
                  </span>
                  <Badge variant={healthQuery.data?.status === 'healthy' ? 'success' : 'warning'}>
                    {healthQuery.isError ? 'Offline' : healthQuery.data?.status ?? 'Checking'}
                  </Badge>
                </div>
                <div className="text-muted-foreground">
                  {healthQuery.data?.service ?? 'KHARIZENT AI'} v{healthQuery.data?.version ?? '—'}
                </div>
              </div>

              <div className="rounded-md border border-border p-3.5 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="flex items-center gap-1.5 font-semibold">
                    <Database className="h-3.5 w-3.5 text-primary" />{' '}
                    {healthQuery.data?.database.mode === 'local'
                      ? 'Local MongoDB'
                      : healthQuery.data?.database.mode === 'atlas'
                        ? 'MongoDB Atlas'
                        : 'Database'}
                  </span>
                  <Badge
                    variant={
                      healthQuery.data?.database.status === 'connected' ? 'success' : 'warning'
                    }
                  >
                    {healthQuery.data?.database.status ?? 'Checking'}
                  </Badge>
                </div>
                <div className="text-muted-foreground">
                  {healthQuery.data?.database.message ?? 'Checking connectivity...'}
                  {healthQuery.data?.database.mode && (
                    <span className="block text-[10px] opacity-80">
                      Mode: {healthQuery.data.database.mode} • DB:{' '}
                      {healthQuery.data.database.database_name}
                    </span>
                  )}
                </div>
              </div>

              <div className="rounded-md border border-border p-3.5 space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold">Gemini AI Service</span>
                  <Badge
                    variant={
                      healthQuery.data?.ai?.status === 'verified_live'
                        ? 'success'
                        : healthQuery.data?.ai?.status === 'verification_failed'
                          ? 'warning'
                          : healthQuery.data?.ai?.configured
                            ? 'info'
                            : 'neutral'
                    }
                  >
                    {healthQuery.data?.ai?.status === 'verified_live'
                      ? 'Verified Live'
                      : healthQuery.data?.ai?.status === 'verification_failed'
                        ? 'Unreachable / Error'
                        : healthQuery.data?.ai?.configured
                          ? 'Configured (Unverified)'
                          : healthQuery.data?.ai?.status ?? 'Checking'}
                  </Badge>
                </div>
                <div className="text-muted-foreground space-y-1">
                  <div>Model: {healthQuery.data?.ai?.model ?? 'gemini-3.5-flash-lite'}</div>
                  {typeof healthQuery.data?.ai?.timeout_ms === 'number' && (
                    <span className="block text-[10px] opacity-80">
                      Timeout: {healthQuery.data.ai.timeout_ms}ms (with deterministic fallback)
                    </span>
                  )}
                  {healthQuery.data?.ai?.verification_message && (
                    <span className="block text-[10px] opacity-90">
                      {healthQuery.data.ai.verification_message}
                    </span>
                  )}
                  {healthQuery.data?.ai?.last_verified_at && (
                    <span className="block text-[10px] opacity-75">
                      Last verified: {new Date(healthQuery.data.ai.last_verified_at).toLocaleString()}
                    </span>
                  )}
                  {healthQuery.data?.ai?.configured && (
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      disabled={verifyingAi}
                      onClick={async () => {
                        setVerifyingAi(true);
                        try {
                          await verifyAiConnectivity();
                          await healthQuery.refetch();
                        } finally {
                          setVerifyingAi(false);
                        }
                      }}
                      className="mt-1 h-6 px-2 text-[10px]"
                    >
                      <RefreshCw className={`h-3 w-3 ${verifyingAi ? 'animate-spin' : ''}`} />
                      {verifyingAi ? 'Verifying...' : 'Verify Live Connectivity'}
                    </Button>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
