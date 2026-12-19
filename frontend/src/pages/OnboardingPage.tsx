import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Check,
  CheckCircle2,
  Compass,
  Cpu,
  GraduationCap,
  Layers,
  Moon,
  Plus,
  RefreshCw,
  ShieldCheck,
  Sliders,
  Sparkles,
  Sun,
  Wrench,
  X,
} from 'lucide-react';
import { KharizentLogo } from '@/components/brand/KharizentLogo';
import { SearchableCombobox, type ComboboxOption } from '@/components/common/SearchableCombobox';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { useAuth } from '@/hooks/useAuth';
import { useTheme } from '@/hooks/useTheme';
import { cn } from '@/lib/utils';
import { fetchMyProfile, submitOnboarding } from '@/services/authService';
import {
  fetchCareerCatalog,
  fetchQualifications,
  fetchSkillCatalog,
  searchInstitutions,
  type InstitutionCatalogItem,
} from '@/services/twinService';
import type { LearningPreference } from '@/types/auth';
import { parseApiError } from '@/lib/apiErrors';

const DRAFT_STORAGE_KEY = 'kharizent_onboarding_draft_v2';
const LEGACY_DRAFT_KEY = 'kharizent_onboarding_draft';

const STEPS = [
  { id: 1, title: 'Academic Background', shortTitle: 'Academics', icon: GraduationCap },
  { id: 2, title: 'Career Goals', shortTitle: 'Goals', icon: Compass },
  { id: 3, title: 'Skills & Baseline', shortTitle: 'Skills', icon: Cpu },
  { id: 4, title: 'Preferences & Review', shortTitle: 'Preferences', icon: Sliders },
] as const;

const LEARNING_PREFERENCE_CARDS: Array<{
  id: LearningPreference;
  title: string;
  description: string;
  bestFor: string;
  icon: typeof Layers;
}> = [
  {
    id: 'balanced',
    title: 'Balanced Learning',
    description: 'Combine foundational concepts, coding practice, and project milestones each week.',
    bestFor: 'Steady all-round readiness',
    icon: Layers,
  },
  {
    id: 'hands_on',
    title: 'Hands-On Coding & Diagnostics',
    description: 'Prioritize CodeArena drills, aptitude practice, and technical checkpoints early.',
    bestFor: 'Interview & coding speed',
    icon: Wrench,
  },
  {
    id: 'project_first',
    title: 'Portfolio Project-First',
    description: 'Learn concepts by building verifiable projects and adding evidence to ProofVault.',
    bestFor: 'Practical builders',
    icon: Sparkles,
  },
  {
    id: 'structured_theory',
    title: 'Structured Fundamentals First',
    description: 'Master prerequisites and core computer science theory in strict topic sequence.',
    bestFor: 'Deep conceptual clarity',
    icon: BookOpen,
  },
];

const SUGGESTED_INTEREST_TAGS = [
  'Backend Systems',
  'Full-Stack Web',
  'Cloud & DevOps',
  'Data Analytics',
  'Applied AI & ML',
  'Cybersecurity',
  'Software Testing & QA',
  'Database Engineering',
  'Embedded & IoT',
  'Product & Business Analysis',
];

interface OnboardingDraft {
  step: number;
  country: string;
  institution: string;
  institutionIsCustom: boolean;
  degree: string;
  degreeIsCustom: boolean;
  branchOrMajor: string;
  branchIsCustom: boolean;
  academicStatus: string;
  graduationYear: number;
  targetRoleSlug: string;
  careerInterests: string[];
  selfReportedSkills: string[];
  customSkills: string[];
  learningPreference: LearningPreference;
  weeklyHours: number;
  aiConsent: boolean;
}

const DEFAULT_DRAFT: OnboardingDraft = {
  step: 1,
  country: 'India',
  institution: '',
  institutionIsCustom: false,
  degree: '',
  degreeIsCustom: false,
  branchOrMajor: '',
  branchIsCustom: false,
  academicStatus: '4th / Final Year Student',
  graduationYear: 2027,
  targetRoleSlug: '',
  careerInterests: [],
  selfReportedSkills: [],
  customSkills: [],
  learningPreference: 'balanced',
  weeklyHours: 10,
  aiConsent: false,
};

function readInitialDraft(): OnboardingDraft {
  try {
    sessionStorage.removeItem(LEGACY_DRAFT_KEY);
    const raw = sessionStorage.getItem(DRAFT_STORAGE_KEY);
    if (!raw) return DEFAULT_DRAFT;
    const parsed = JSON.parse(raw) as Partial<OnboardingDraft>;
    return {
      ...DEFAULT_DRAFT,
      ...parsed,
      careerInterests: Array.isArray(parsed.careerInterests) ? parsed.careerInterests : [],
      selfReportedSkills: Array.isArray(parsed.selfReportedSkills)
        ? parsed.selfReportedSkills
        : [],
      customSkills: Array.isArray(parsed.customSkills) ? parsed.customSkills : [],
      aiConsent: Boolean(parsed.aiConsent),
    };
  } catch {
    return DEFAULT_DRAFT;
  }
}

export function OnboardingPage() {
  const navigate = useNavigate();
  const { user, refreshUser } = useAuth();
  const { theme, toggleTheme } = useTheme();

  const initialDraft = useMemo(() => readInitialDraft(), []);
  const [step, setStep] = useState<number>(initialDraft.step);

  // Step 1 — Academic Background
  const [country, setCountry] = useState(initialDraft.country);
  const [institution, setInstitution] = useState(initialDraft.institution);
  const [institutionIsCustom, setInstitutionIsCustom] = useState(initialDraft.institutionIsCustom);
  const [institutionQuery, setInstitutionQuery] = useState('');
  const [debouncedInstQuery, setDebouncedInstQuery] = useState('');
  const [instLimit, setInstLimit] = useState(15);
  const [degree, setDegree] = useState(initialDraft.degree);
  const [degreeIsCustom, setDegreeIsCustom] = useState(initialDraft.degreeIsCustom);
  const [branchOrMajor, setBranchOrMajor] = useState(initialDraft.branchOrMajor);
  const [branchIsCustom, setBranchIsCustom] = useState(initialDraft.branchIsCustom);
  const [academicStatus, setAcademicStatus] = useState(initialDraft.academicStatus);
  const [graduationYear, setGraduationYear] = useState<number>(initialDraft.graduationYear);

  // Step 2 — Career Goals
  const [targetRoleSlug, setTargetRoleSlug] = useState(initialDraft.targetRoleSlug);
  const [careerInterests, setCareerInterests] = useState<string[]>(initialDraft.careerInterests);
  const [customInterestInput, setCustomInterestInput] = useState('');

  // Step 3 — Skills & Competency Baseline
  const [selfReportedSkills, setSelfReportedSkills] = useState<string[]>(
    initialDraft.selfReportedSkills,
  );
  const [customSkills, setCustomSkills] = useState<string[]>(initialDraft.customSkills);
  const [skillSearch, setSkillSearch] = useState('');
  const [customSkillInput, setCustomSkillInput] = useState('');

  // Step 4 — Learning Preferences & AI Consent
  const [learningPreference, setLearningPreference] = useState<LearningPreference>(
    initialDraft.learningPreference,
  );
  const [weeklyHours, setWeeklyHours] = useState<number>(initialDraft.weeklyHours);
  const [aiConsent, setAiConsent] = useState<boolean>(initialDraft.aiConsent);

  // Submission & validation state
  const [stepErrors, setStepErrors] = useState<Record<string, string>>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [isRetryableError, setIsRetryableError] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [draftHydratedFromProfile, setDraftHydratedFromProfile] = useState(false);

  // Debounce institution search query
  useEffect(() => {
    const timer = window.setTimeout(() => {
      setDebouncedInstQuery(institutionQuery.trim());
      setInstLimit(15);
    }, 220);
    return () => window.clearTimeout(timer);
  }, [institutionQuery]);

  // Persist draft safely to sessionStorage on change
  useEffect(() => {
    try {
      const payload: OnboardingDraft = {
        step,
        country,
        institution,
        institutionIsCustom,
        degree,
        degreeIsCustom,
        branchOrMajor,
        branchIsCustom,
        academicStatus,
        graduationYear,
        targetRoleSlug,
        careerInterests,
        selfReportedSkills,
        customSkills,
        learningPreference,
        weeklyHours,
        aiConsent,
      };
      sessionStorage.setItem(DRAFT_STORAGE_KEY, JSON.stringify(payload));
    } catch {
      // Ignore private-mode storage failures
    }
  }, [
    step,
    country,
    institution,
    institutionIsCustom,
    degree,
    degreeIsCustom,
    branchOrMajor,
    branchIsCustom,
    academicStatus,
    graduationYear,
    targetRoleSlug,
    careerInterests,
    selfReportedSkills,
    customSkills,
    learningPreference,
    weeklyHours,
    aiConsent,
  ]);

  // Queries for catalogs and existing profile
  const qualificationsQuery = useQuery({
    queryKey: ['catalog-qualifications'],
    queryFn: fetchQualifications,
  });

  const institutionsQuery = useQuery({
    queryKey: ['catalog-institutions', debouncedInstQuery, country, instLimit],
    queryFn: () =>
      searchInstitutions({
        q: debouncedInstQuery || undefined,
        country: country === 'Other / International' ? undefined : country,
        limit: instLimit,
        offset: 0,
      }),
    enabled: !institutionIsCustom,
  });

  const rolesQuery = useQuery({
    queryKey: ['catalog-roles'],
    queryFn: fetchCareerCatalog,
  });

  const skillsQuery = useQuery({
    queryKey: ['catalog-skills'],
    queryFn: fetchSkillCatalog,
  });

  const existingProfileQuery = useQuery({
    queryKey: ['my-profile-onboarding'],
    queryFn: fetchMyProfile,
  });

  // Hydrate only if user previously saved an existing profile and local draft has no edits yet
  useEffect(() => {
    const p = existingProfileQuery.data;
    if (!p || draftHydratedFromProfile) return;
    setDraftHydratedFromProfile(true);
    if (!p.onboarding_completed) return;

    setCountry((prev) => prev || p.country || 'India');
    if (p.institution && !institution) {
      setInstitution(p.institution);
      setInstitutionIsCustom(Boolean(p.institution_is_custom));
    }
    if (p.degree && !degree) setDegree(p.degree);
    if (p.branch_or_major && !branchOrMajor) setBranchOrMajor(p.branch_or_major);
    if (p.academic_status) setAcademicStatus(p.academic_status);
    if (p.graduation_year) setGraduationYear(p.graduation_year);
    if (p.target_role_slug && !targetRoleSlug) setTargetRoleSlug(p.target_role_slug);
    if (p.career_interests.length > 0 && careerInterests.length === 0) {
      setCareerInterests(p.career_interests);
    }
    if (p.self_reported_skills.length > 0 && selfReportedSkills.length === 0) {
      setSelfReportedSkills(p.self_reported_skills);
    }
    if ((p.custom_skills ?? []).length > 0 && customSkills.length === 0) {
      setCustomSkills(p.custom_skills ?? []);
    }
    if (p.learning_preference) setLearningPreference(p.learning_preference);
    if (p.weekly_learning_hours) setWeeklyHours(p.weekly_learning_hours);
    setAiConsent(Boolean(p.ai_processing_consent));
  }, [
    existingProfileQuery.data,
    draftHydratedFromProfile,
    institution,
    degree,
    branchOrMajor,
    targetRoleSlug,
    careerInterests.length,
    selfReportedSkills.length,
    customSkills.length,
  ]);

  const countries = qualificationsQuery.data?.countries ?? [
    'India',
    'United States',
    'United Kingdom',
    'Canada',
    'Germany',
    'Singapore',
    'Australia',
    'Other / International',
  ];

  const academicStatuses = qualificationsQuery.data?.academic_statuses ?? [
    '1st Year Student',
    '2nd Year Student',
    '3rd Year Student',
    '4th / Final Year Student',
    'Postgraduate Student',
    'Recent Graduate',
    'Working Professional / Career Switcher',
  ];

  const degreeOptions: ComboboxOption[] = useMemo(() => {
    const list = qualificationsQuery.data?.degrees ?? [];
    return list.map((d) => ({
      value: d.label,
      label: d.label,
      badge: d.category,
    }));
  }, [qualificationsQuery.data]);

  const selectedDegreeCatalog = useMemo(() => {
    const list = qualificationsQuery.data?.degrees ?? [];
    return list.find((d) => d.label === degree);
  }, [qualificationsQuery.data, degree]);

  const specializationOptions: ComboboxOption[] = useMemo(() => {
    if (selectedDegreeCatalog) {
      return selectedDegreeCatalog.specializations.map((spec) => ({
        value: spec,
        label: spec,
        badge: selectedDegreeCatalog.category,
      }));
    }
    // If custom degree was entered, pool unique specializations across catalog so user can still pick or use custom
    const list = qualificationsQuery.data?.degrees ?? [];
    const seen = new Set<string>();
    const combined: ComboboxOption[] = [];
    for (const d of list) {
      for (const spec of d.specializations) {
        if (!seen.has(spec)) {
          seen.add(spec);
          combined.push({ value: spec, label: spec, badge: d.category });
        }
      }
    }
    return combined;
  }, [selectedDegreeCatalog, qualificationsQuery.data]);

  const institutionOptions: ComboboxOption[] = useMemo(() => {
    const items: InstitutionCatalogItem[] = institutionsQuery.data?.items ?? [];
    return items.map((inst) => ({
      value: inst.name,
      label: inst.name,
      subtitle: `${inst.city}, ${inst.district} District, ${inst.state}`,
      badge: inst.abbreviation || inst.institution_type,
    }));
  }, [institutionsQuery.data]);

  const roleCatalog = useMemo(() => rolesQuery.data?.roles ?? [], [rolesQuery.data]);

  const roleOptions: ComboboxOption[] = useMemo(
    () =>
      roleCatalog.map((r) => ({
        value: r.slug,
        label: r.title,
        subtitle: r.summary,
        badge: r.category,
      })),
    [roleCatalog],
  );

  const selectedRole = useMemo(
    () => roleCatalog.find((r) => r.slug === targetRoleSlug),
    [roleCatalog, targetRoleSlug],
  );

  const skillCatalog = useMemo(() => skillsQuery.data?.skills ?? [], [skillsQuery.data]);

  const filteredSkillOptions = useMemo(() => {
    const q = skillSearch.trim().toLowerCase();
    return skillCatalog
      .filter((s) => !selfReportedSkills.includes(s.name))
      .filter((s) => {
        if (!q) return true;
        return (
          s.name.toLowerCase().includes(q) ||
          s.category.toLowerCase().includes(q) ||
          s.aliases.some((a) => a.toLowerCase().includes(q))
        );
      })
      .slice(0, 18);
  }, [skillCatalog, selfReportedSkills, skillSearch]);

  const toggleInterest = (tag: string) => {
    setCareerInterests((prev) =>
      prev.includes(tag) ? prev.filter((item) => item !== tag) : [...prev, tag],
    );
  };

  const addCustomInterest = () => {
    const trimmed = customInterestInput.trim();
    if (!trimmed) return;
    if (!careerInterests.some((i) => i.toLowerCase() === trimmed.toLowerCase())) {
      setCareerInterests((prev) => [...prev, trimmed]);
    }
    setCustomInterestInput('');
  };

  const addNormalizedSkill = (skillName: string) => {
    if (!selfReportedSkills.includes(skillName)) {
      setSelfReportedSkills((prev) => [...prev, skillName]);
      setStepErrors((prev) => {
        const next = { ...prev };
        delete next.skills;
        return next;
      });
    }
  };

  const removeNormalizedSkill = (skillName: string) => {
    setSelfReportedSkills((prev) => prev.filter((s) => s !== skillName));
  };

  const addCustomSkill = () => {
    const trimmed = customSkillInput.trim();
    if (!trimmed) return;
    // Check if it directly matches an existing normalized skill name
    const normalizedMatch = skillCatalog.find(
      (s) =>
        s.name.toLowerCase() === trimmed.toLowerCase() ||
        s.aliases.some((a) => a.toLowerCase() === trimmed.toLowerCase()),
    );
    if (normalizedMatch) {
      addNormalizedSkill(normalizedMatch.name);
      setCustomSkillInput('');
      return;
    }
    if (!customSkills.some((s) => s.toLowerCase() === trimmed.toLowerCase())) {
      setCustomSkills((prev) => [...prev, trimmed]);
      setStepErrors((prev) => {
        const next = { ...prev };
        delete next.skills;
        return next;
      });
    }
    setCustomSkillInput('');
  };

  const removeCustomSkill = (skillName: string) => {
    setCustomSkills((prev) => prev.filter((s) => s !== skillName));
  };

  const validateStep = (targetStep: number): boolean => {
    const errors: Record<string, string> = {};

    if (targetStep === 1) {
      if (!country.trim()) errors.country = 'Select your country or region.';
      if (institution.trim().length < 2) {
        errors.institution = 'Select your institution or enter a custom name.';
      }
      if (degree.trim().length < 2) {
        errors.degree = 'Select your degree or enter your qualification.';
      }
      if (branchOrMajor.trim().length < 2) {
        errors.branchOrMajor = 'Select your branch/specialization or enter a custom field.';
      }
      if (!academicStatus.trim()) {
        errors.academicStatus = 'Select your current academic or career stage.';
      }
      if (Number.isNaN(graduationYear) || graduationYear < 2015 || graduationYear > 2035) {
        errors.graduationYear = 'Enter a valid year between 2015 and 2035.';
      }
    }

    if (targetStep === 2) {
      if (!targetRoleSlug.trim()) {
        errors.targetRoleSlug = 'Choose a primary target career role to benchmark your Career Twin.';
      }
    }

    if (targetStep === 3) {
      if (selfReportedSkills.length + customSkills.length < 1) {
        errors.skills =
          'Select at least one skill from the catalog or add a custom skill to initialize your baseline.';
      }
    }

    setStepErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleContinue = () => {
    if (!validateStep(step)) return;
    setSubmitError(null);
    setStep((prev) => Math.min(4, prev + 1));
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleBack = () => {
    setSubmitError(null);
    setStep((prev) => Math.max(1, prev - 1));
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleSubmit = async () => {
    // Re-validate steps 1-3 before sending to API
    for (const s of [1, 2, 3]) {
      if (!validateStep(s)) {
        setStep(s);
        return;
      }
    }

    setSubmitError(null);
    setIsRetryableError(false);
    setSubmitting(true);

    try {
      await submitOnboarding({
        country: country.trim(),
        institution: institution.trim(),
        institution_is_custom: institutionIsCustom,
        degree: degree.trim(),
        branch_or_major: branchOrMajor.trim(),
        academic_status: academicStatus.trim(),
        graduation_year: graduationYear,
        target_role_slug: targetRoleSlug,
        career_interests: careerInterests,
        self_reported_skills: selfReportedSkills,
        custom_skills: customSkills,
        weekly_learning_hours: weeklyHours,
        learning_preference: learningPreference,
        ai_processing_consent: aiConsent,
      });

      try {
        sessionStorage.removeItem(DRAFT_STORAGE_KEY);
      } catch {
        // Ignore
      }
      await refreshUser();
      navigate('/dashboard');
    } catch (err) {
      const parsed = parseApiError(
        err,
        'Unable to save onboarding details right now. Your inputs have been preserved.',
      );
      setSubmitError(parsed.message);
      setIsRetryableError(parsed.isRetryable);
    } finally {
      setSubmitting(false);
    }
  };

  const instProvenance = institutionsQuery.data?.provenance;
  const provenanceNote = instProvenance
    ? `${instProvenance.coverage} (${instProvenance.source}, updated ${instProvenance.updated_at})`
    : 'Verified starter directory (major Indian institutions). Use custom entry if yours is unlisted.';

  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-20 border-b border-border bg-card/95 backdrop-blur">
        <div className="mx-auto flex max-w-4xl items-center justify-between px-4 py-3">
          <KharizentLogo size="md" />
          <div className="flex items-center gap-3">
            {user?.onboarding_completed && (
              <Button variant="ghost" size="sm" onClick={() => navigate('/dashboard')}>
                Back to Dashboard
              </Button>
            )}
            <Button
              type="button"
              variant="ghost"
              size="sm"
              aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
              onClick={toggleTheme}
            >
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-4xl px-4 py-8">
        <div className="mb-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-border bg-card px-3 py-1 text-xs font-medium text-muted-foreground">
            <span>Personal Career Digital Twin Setup</span>
            <span className="text-border">•</span>
            <span>Step {step} of 4</span>
          </div>
          <h1 className="mt-3 text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
            Configure your Career Digital Twin
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {user?.full_name ? `Welcome, ${user.full_name}. ` : ''}
            Tell us about your academic background, career direction, and starting skills so your
            dashboard adapts to you.
          </p>
        </div>

        {/* Progress Indicator */}
        <nav aria-label="Onboarding progress" className="mb-8">
          <ol className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {STEPS.map((item) => {
              const Icon = item.icon;
              const isCompleted = step > item.id;
              const isCurrent = step === item.id;
              const canJumpBack = item.id < step;

              return (
                <li key={item.id}>
                  <button
                    type="button"
                    disabled={!canJumpBack && !isCurrent}
                    onClick={() => {
                      if (canJumpBack) {
                        setSubmitError(null);
                        setStep(item.id);
                      }
                    }}
                    className={cn(
                      'flex w-full items-center gap-2.5 rounded-lg border px-3 py-2.5 text-left transition-colors',
                      isCurrent
                        ? 'border-primary bg-primary/8 text-foreground'
                        : isCompleted
                          ? 'border-emerald-500/40 bg-emerald-500/5 text-foreground hover:bg-emerald-500/10'
                          : 'border-border bg-card/60 text-muted-foreground opacity-75',
                    )}
                  >
                    <span
                      className={cn(
                        'flex h-7 w-7 shrink-0 items-center justify-center rounded-md text-xs font-semibold',
                        isCurrent
                          ? 'bg-primary text-primary-foreground'
                          : isCompleted
                            ? 'bg-emerald-600 text-white'
                            : 'bg-muted text-muted-foreground',
                      )}
                    >
                      {isCompleted ? <Check className="h-3.5 w-3.5" /> : <Icon className="h-3.5 w-3.5" />}
                    </span>
                    <span className="min-w-0">
                      <span className="block text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
                        Step {item.id}
                      </span>
                      <span className="block truncate text-xs font-semibold">
                        {item.shortTitle}
                      </span>
                    </span>
                  </button>
                </li>
              );
            })}
          </ol>
        </nav>

        {/* Step Content Card */}
        <Card className="shadow-sm">
          {step === 1 && (
            <>
              <CardHeader>
                <CardTitle className="text-lg">1. Academic Background</CardTitle>
                <CardDescription>
                  Supports engineering, science, arts, commerce, management, diploma, and
                  postgraduate qualifications.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-5">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <label htmlFor="onb-country" className="block text-xs font-medium">
                      Country / Region
                    </label>
                    <select
                      id="onb-country"
                      value={country}
                      onChange={(e) => {
                        const next = e.target.value;
                        setCountry(next);
                        if (next !== 'India' && !institution) {
                          setInstitutionIsCustom(true);
                        } else if (next === 'India' && institutionIsCustom && !institution) {
                          setInstitutionIsCustom(false);
                        }
                      }}
                      className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                    >
                      {countries.map((c) => (
                        <option key={c} value={c}>
                          {c}
                        </option>
                      ))}
                    </select>
                    {stepErrors.country && (
                      <p className="text-[11px] text-red-600 dark:text-red-400">
                        {stepErrors.country}
                      </p>
                    )}
                  </div>

                  <div className="space-y-1.5">
                    <label htmlFor="onb-status" className="block text-xs font-medium">
                      Current Academic or Career Stage
                    </label>
                    <select
                      id="onb-status"
                      value={academicStatus}
                      onChange={(e) => setAcademicStatus(e.target.value)}
                      className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                    >
                      {academicStatuses.map((st) => (
                        <option key={st} value={st}>
                          {st}
                        </option>
                      ))}
                    </select>
                    {stepErrors.academicStatus && (
                      <p className="text-[11px] text-red-600 dark:text-red-400">
                        {stepErrors.academicStatus}
                      </p>
                    )}
                  </div>
                </div>

                {/* Institution Search or Custom Entry */}
                {!institutionIsCustom ? (
                  <div className="space-y-1.5">
                    <SearchableCombobox
                      id="onb-institution"
                      label="Institution / University"
                      placeholder="Search by college name, abbreviation (e.g. NIT, IIT, VIT), city, or state..."
                      options={institutionOptions}
                      value={institution}
                      query={institutionQuery}
                      onQueryChange={setInstitutionQuery}
                      isLoading={institutionsQuery.isLoading}
                      hasMore={Boolean(institutionsQuery.data?.has_more)}
                      onLoadMore={() => setInstLimit((prev) => prev + 15)}
                      onSelect={(opt) => {
                        setInstitution(opt.value);
                        setInstitutionIsCustom(false);
                        setStepErrors((prev) => {
                          const next = { ...prev };
                          delete next.institution;
                          return next;
                        });
                      }}
                      customOptionLabel="My institution is not listed (enter manually)"
                      onSelectCustom={(searchText) => {
                        setInstitutionIsCustom(true);
                        if (searchText) setInstitution(searchText);
                        setStepErrors((prev) => {
                          const next = { ...prev };
                          delete next.institution;
                          return next;
                        });
                      }}
                      footerNote={provenanceNote}
                      error={stepErrors.institution}
                    />
                  </div>
                ) : (
                  <div className="space-y-1.5">
                    <div className="flex items-center justify-between">
                      <label htmlFor="onb-custom-institution" className="text-xs font-medium">
                        Institution / University (Custom Entry)
                      </label>
                      <button
                        type="button"
                        onClick={() => {
                          setInstitutionIsCustom(false);
                          setInstitutionQuery('');
                        }}
                        className="text-xs font-medium text-primary hover:underline"
                      >
                        Search verified directory instead
                      </button>
                    </div>
                    <input
                      id="onb-custom-institution"
                      value={institution}
                      onChange={(e) => {
                        setInstitution(e.target.value);
                        setStepErrors((prev) => {
                          const next = { ...prev };
                          delete next.institution;
                          return next;
                        });
                      }}
                      placeholder={
                        country === 'India'
                          ? 'Enter your college, institute, or university name'
                          : 'Enter your international university or institution name'
                      }
                      className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                    />
                    <p className="text-[11px] text-muted-foreground">
                      Recorded as a custom institution entry on your profile.
                    </p>
                    {stepErrors.institution && (
                      <p className="text-[11px] text-red-600 dark:text-red-400">
                        {stepErrors.institution}
                      </p>
                    )}
                  </div>
                )}

                {/* Degree & Specialization */}
                <div className="grid gap-4 sm:grid-cols-2">
                  {!degreeIsCustom ? (
                    <SearchableCombobox
                      id="onb-degree"
                      label="Degree / Qualification"
                      placeholder="Search degree (e.g. B.Tech, B.Sc, B.Com, BBA, MBA, Diploma)..."
                      options={degreeOptions}
                      value={degree}
                      onSelect={(opt) => {
                        setDegree(opt.value);
                        setDegreeIsCustom(false);
                        // Reset specialization when degree changes so options match new degree
                        const matched = (qualificationsQuery.data?.degrees ?? []).find(
                          (d) => d.label === opt.value,
                        );
                        if (matched && !matched.specializations.includes(branchOrMajor)) {
                          setBranchOrMajor('');
                          setBranchIsCustom(false);
                        }
                        setStepErrors((prev) => {
                          const next = { ...prev };
                          delete next.degree;
                          return next;
                        });
                      }}
                      customOptionLabel="My degree is not listed (enter manually)"
                      onSelectCustom={(text) => {
                        setDegreeIsCustom(true);
                        if (text) setDegree(text);
                      }}
                      error={stepErrors.degree}
                    />
                  ) : (
                    <div className="space-y-1.5">
                      <div className="flex items-center justify-between">
                        <label htmlFor="onb-custom-degree" className="text-xs font-medium">
                          Degree / Qualification (Custom)
                        </label>
                        <button
                          type="button"
                          onClick={() => setDegreeIsCustom(false)}
                          className="text-xs font-medium text-primary hover:underline"
                        >
                          Choose from list
                        </button>
                      </div>
                      <input
                        id="onb-custom-degree"
                        value={degree}
                        onChange={(e) => setDegree(e.target.value)}
                        placeholder="e.g., B.Voc Software Development"
                        className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                      />
                      {stepErrors.degree && (
                        <p className="text-[11px] text-red-600 dark:text-red-400">
                          {stepErrors.degree}
                        </p>
                      )}
                    </div>
                  )}

                  {!branchIsCustom ? (
                    <SearchableCombobox
                      id="onb-branch"
                      label="Branch / Specialization"
                      placeholder={
                        degree
                          ? 'Search specializations for your degree...'
                          : 'Select a degree first or search specializations...'
                      }
                      options={specializationOptions}
                      value={branchOrMajor}
                      onSelect={(opt) => {
                        setBranchOrMajor(opt.value);
                        setBranchIsCustom(false);
                        setStepErrors((prev) => {
                          const next = { ...prev };
                          delete next.branchOrMajor;
                          return next;
                        });
                      }}
                      customOptionLabel="My specialization is not listed (enter manually)"
                      onSelectCustom={(text) => {
                        setBranchIsCustom(true);
                        if (text) setBranchOrMajor(text);
                      }}
                      error={stepErrors.branchOrMajor}
                    />
                  ) : (
                    <div className="space-y-1.5">
                      <div className="flex items-center justify-between">
                        <label htmlFor="onb-custom-branch" className="text-xs font-medium">
                          Branch / Specialization (Custom)
                        </label>
                        <button
                          type="button"
                          onClick={() => setBranchIsCustom(false)}
                          className="text-xs font-medium text-primary hover:underline"
                        >
                          Choose from list
                        </button>
                      </div>
                      <input
                        id="onb-custom-branch"
                        value={branchOrMajor}
                        onChange={(e) => setBranchOrMajor(e.target.value)}
                        placeholder="e.g., Quantitative Economics"
                        className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                      />
                      {stepErrors.branchOrMajor && (
                        <p className="text-[11px] text-red-600 dark:text-red-400">
                          {stepErrors.branchOrMajor}
                        </p>
                      )}
                    </div>
                  )}
                </div>

                <div className="max-w-xs space-y-1.5">
                  <label htmlFor="onb-grad-year" className="block text-xs font-medium">
                    Expected or Actual Graduation Year
                  </label>
                  <input
                    id="onb-grad-year"
                    type="number"
                    min={2015}
                    max={2035}
                    value={graduationYear}
                    onChange={(e) => setGraduationYear(Number(e.target.value))}
                    className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                  />
                  {stepErrors.graduationYear && (
                    <p className="text-[11px] text-red-600 dark:text-red-400">
                      {stepErrors.graduationYear}
                    </p>
                  )}
                </div>
              </CardContent>
            </>
          )}

          {step === 2 && (
            <>
              <CardHeader>
                <CardTitle className="text-lg">2. Career Goals</CardTitle>
                <CardDescription>
                  Select the primary career role you want your Career Digital Twin benchmarked
                  against. Secondary interests are optional.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-6">
                <SearchableCombobox
                  id="onb-target-role"
                  label="Primary Target Role (15 Curated Roles)"
                  placeholder="Search target career (e.g., Backend Engineer, Data Analyst, AI/ML Engineer)..."
                  options={roleOptions}
                  value={targetRoleSlug}
                  isLoading={rolesQuery.isLoading}
                  onSelect={(opt) => {
                    setTargetRoleSlug(opt.value);
                    setStepErrors((prev) => {
                      const next = { ...prev };
                      delete next.targetRoleSlug;
                      return next;
                    });
                  }}
                  error={stepErrors.targetRoleSlug}
                />

                {selectedRole && (
                  <div className="rounded-lg border border-primary/25 bg-primary/5 p-4 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="font-semibold text-sm text-foreground">
                        {selectedRole.title}
                      </div>
                      <Badge variant="info">{selectedRole.category}</Badge>
                    </div>
                    <p className="mt-1.5 leading-relaxed text-muted-foreground">
                      {selectedRole.summary}
                    </p>
                    {selectedRole.requirements && selectedRole.requirements.length > 0 && (
                      <div className="mt-3">
                        <div className="mb-1.5 text-[11px] font-medium text-muted-foreground">
                          Key competency areas benchmarked for this role:
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {selectedRole.requirements.slice(0, 6).map((req) => (
                            <Badge key={req.skill_id} variant="neutral">
                              {req.skill_id.replace(/-/g, ' ')}
                            </Badge>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}

                <div className="space-y-3 border-t border-border pt-5">
                  <div>
                    <div className="text-xs font-medium text-foreground">
                      Secondary Career Interests (Optional)
                    </div>
                    <p className="mt-0.5 text-[11px] text-muted-foreground">
                      Explore adjacent domains without affecting your primary role benchmark. Leave
                      empty if undecided.
                    </p>
                  </div>

                  {careerInterests.length > 0 && (
                    <div className="flex flex-wrap gap-1.5" aria-label="Selected interests">
                      {careerInterests.map((interest) => (
                        <span
                          key={interest}
                          className="inline-flex items-center gap-1 rounded-full border border-primary/30 bg-primary/10 px-2.5 py-1 text-xs font-medium text-foreground"
                        >
                          <span>{interest}</span>
                          <button
                            type="button"
                            aria-label={`Remove interest ${interest}`}
                            onClick={() => toggleInterest(interest)}
                            className="rounded-full p-0.5 text-muted-foreground hover:bg-muted hover:text-foreground"
                          >
                            <X className="h-3 w-3" />
                          </button>
                        </span>
                      ))}
                    </div>
                  )}

                  <div className="flex flex-wrap gap-1.5">
                    {SUGGESTED_INTEREST_TAGS.map((tag) => {
                      const active = careerInterests.includes(tag);
                      return (
                        <button
                          key={tag}
                          type="button"
                          onClick={() => toggleInterest(tag)}
                          className={cn(
                            'rounded-md border px-2.5 py-1 text-xs transition-colors',
                            active
                              ? 'border-primary bg-primary text-primary-foreground'
                              : 'border-border bg-background text-muted-foreground hover:bg-muted hover:text-foreground',
                          )}
                        >
                          {active ? `✓ ${tag}` : `+ ${tag}`}
                        </button>
                      );
                    })}
                  </div>

                  <div className="flex max-w-md gap-2">
                    <input
                      aria-label="Custom career interest"
                      value={customInterestInput}
                      onChange={(e) => setCustomInterestInput(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') {
                          e.preventDefault();
                          addCustomInterest();
                        }
                      }}
                      placeholder="Add another career interest..."
                      className="h-9 flex-1 rounded-md border border-input bg-background px-3 text-xs"
                    />
                    <Button type="button" variant="outline" size="sm" onClick={addCustomInterest}>
                      <Plus className="mr-1 h-3.5 w-3.5" />
                      Add
                    </Button>
                  </div>
                </div>
              </CardContent>
            </>
          )}

          {step === 3 && (
            <>
              <CardHeader>
                <CardTitle className="text-lg">3. Skills & Competency Baseline</CardTitle>
                <CardDescription>
                  Select the skills you already have familiarity with. Nothing is preselected so
                  your twin starts purely from your real inputs.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-5">
                <div className="flex items-start gap-3 rounded-lg border border-amber-500/30 bg-amber-500/5 p-3.5 text-xs">
                  <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
                  <div className="space-y-0.5">
                    <div className="font-medium text-foreground">
                      Claimed vs. Assessment-Verified Skills
                    </div>
                    <p className="text-muted-foreground">
                      Skills selected during onboarding are recorded as{' '}
                      <strong className="text-foreground">Self-Reported (Claimed)</strong>. They
                      become <strong className="text-foreground">Verified Competencies</strong> once
                      backed by ProofVault projects, AptiCore, CodeArena, Technical Assessments, or
                      InterviewLab evidence.
                    </p>
                  </div>
                </div>

                {/* Selected Normalized Skills */}
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-foreground">
                      Selected Normalized Skills ({selfReportedSkills.length})
                    </span>
                    <span className="text-muted-foreground">Mapped to scoring taxonomy</span>
                  </div>
                  {selfReportedSkills.length === 0 ? (
                    <div className="rounded-md border border-dashed border-border p-3 text-xs text-muted-foreground">
                      No skills selected yet. Search the catalog below to add your starting skills.
                    </div>
                  ) : (
                    <div className="flex flex-wrap gap-1.5">
                      {selfReportedSkills.map((skill) => (
                        <span
                          key={skill}
                          className="inline-flex items-center gap-1.5 rounded-full border border-amber-500/40 bg-amber-500/10 px-2.5 py-1 text-xs font-medium text-foreground"
                        >
                          <span>{skill}</span>
                          <span className="text-[10px] text-amber-700 dark:text-amber-300">
                            Claimed
                          </span>
                          <button
                            type="button"
                            aria-label={`Remove skill ${skill}`}
                            onClick={() => removeNormalizedSkill(skill)}
                            className="rounded-full p-0.5 text-muted-foreground hover:bg-muted hover:text-foreground"
                          >
                            <X className="h-3 w-3" />
                          </button>
                        </span>
                      ))}
                    </div>
                  )}
                </div>

                {/* Searchable Normalized Skill Catalog */}
                <div className="space-y-2.5 rounded-lg border border-border bg-muted/20 p-3.5">
                  <label htmlFor="onb-skill-search" className="block text-xs font-medium">
                    Search Skill Catalog
                  </label>
                  <input
                    id="onb-skill-search"
                    value={skillSearch}
                    onChange={(e) => setSkillSearch(e.target.value)}
                    placeholder="Filter skills (e.g., Python, SQL, React, Git, Machine Learning, Aptitude)..."
                    className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                  />
                  {skillsQuery.isLoading ? (
                    <p className="text-xs text-muted-foreground">Loading skill taxonomy...</p>
                  ) : filteredSkillOptions.length === 0 ? (
                    <p className="text-xs text-muted-foreground">
                      No matching unadded skills in catalog. You can add an unmapped custom skill
                      below.
                    </p>
                  ) : (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {filteredSkillOptions.map((skill) => (
                        <button
                          key={skill.id}
                          type="button"
                          onClick={() => addNormalizedSkill(skill.name)}
                          className="inline-flex items-center gap-1 rounded-md border border-border bg-card px-2.5 py-1 text-xs text-foreground transition-colors hover:border-primary hover:bg-primary/5"
                        >
                          <Plus className="h-3 w-3 text-primary" />
                          <span>{skill.name}</span>
                          <span className="text-[10px] text-muted-foreground">
                            {skill.category}
                          </span>
                        </button>
                      ))}
                    </div>
                  )}
                </div>

                {/* Optional Unmapped Custom Skills */}
                <div className="space-y-2 border-t border-border pt-4">
                  <div>
                    <label htmlFor="onb-custom-skill" className="block text-xs font-medium">
                      Additional Custom Skills (Optional)
                    </label>
                    <p className="text-[11px] text-muted-foreground">
                      Add tools or domain skills not found above. Stored separately from
                      normalized role scoring until mapped.
                    </p>
                  </div>
                  <div className="flex max-w-md gap-2">
                    <input
                      id="onb-custom-skill"
                      value={customSkillInput}
                      onChange={(e) => setCustomSkillInput(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') {
                          e.preventDefault();
                          addCustomSkill();
                        }
                      }}
                      placeholder="e.g., Tally Prime, MATLAB, AutoCAD..."
                      className="h-9 flex-1 rounded-md border border-input bg-background px-3 text-xs"
                    />
                    <Button type="button" variant="outline" size="sm" onClick={addCustomSkill}>
                      <Plus className="mr-1 h-3.5 w-3.5" />
                      Add Custom
                    </Button>
                  </div>
                  {customSkills.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {customSkills.map((cs) => (
                        <span
                          key={cs}
                          className="inline-flex items-center gap-1.5 rounded-full border border-border bg-muted/50 px-2.5 py-1 text-xs"
                        >
                          <span>{cs}</span>
                          <span className="text-[10px] text-muted-foreground">Custom</span>
                          <button
                            type="button"
                            aria-label={`Remove custom skill ${cs}`}
                            onClick={() => removeCustomSkill(cs)}
                            className="rounded-full p-0.5 text-muted-foreground hover:text-foreground"
                          >
                            <X className="h-3 w-3" />
                          </button>
                        </span>
                      ))}
                    </div>
                  )}
                </div>

                {stepErrors.skills && (
                  <p className="text-xs font-medium text-red-600 dark:text-red-400">
                    {stepErrors.skills}
                  </p>
                )}
              </CardContent>
            </>
          )}

          {step === 4 && (
            <>
              <CardHeader>
                <CardTitle className="text-lg">4. Learning Preferences, AI Consent & Review</CardTitle>
                <CardDescription>
                  Tailor your PathForge roadmap pace and review your profile before creating your
                  Career Digital Twin.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-6">
                {/* 4 Learning Style Cards */}
                <div className="space-y-2">
                  <div className="text-xs font-medium text-foreground">
                    Preferred Learning Approach
                  </div>
                  <div
                    role="radiogroup"
                    aria-label="Preferred learning approach"
                    className="grid gap-3 sm:grid-cols-2"
                  >
                    {LEARNING_PREFERENCE_CARDS.map((card) => {
                      const CardIcon = card.icon;
                      const selected = learningPreference === card.id;
                      return (
                        <button
                          key={card.id}
                          type="button"
                          role="radio"
                          aria-checked={selected}
                          onClick={() => setLearningPreference(card.id)}
                          className={cn(
                            'flex flex-col items-start rounded-lg border p-3.5 text-left transition-colors',
                            selected
                              ? 'border-primary bg-primary/8 ring-1 ring-primary'
                              : 'border-border bg-background hover:bg-muted/40',
                          )}
                        >
                          <div className="flex w-full items-center justify-between gap-2">
                            <span className="flex items-center gap-2 text-sm font-semibold text-foreground">
                              <CardIcon className="h-4 w-4 text-primary" />
                              {card.title}
                            </span>
                            {selected && <CheckCircle2 className="h-4 w-4 text-primary" />}
                          </div>
                          <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">
                            {card.description}
                          </p>
                          <span className="mt-2 rounded bg-muted px-2 py-0.5 text-[10px] font-medium text-muted-foreground">
                            Best for: {card.bestFor}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Weekly Availability */}
                <div className="space-y-2.5 border-t border-border pt-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <label htmlFor="onb-hours" className="text-xs font-medium text-foreground">
                      Weekly Learning Availability
                    </label>
                    <span className="rounded-md bg-primary/10 px-2.5 py-0.5 text-xs font-semibold text-primary">
                      {weeklyHours} hours / week
                    </span>
                  </div>
                  <input
                    id="onb-hours"
                    type="range"
                    min={2}
                    max={40}
                    step={1}
                    value={weeklyHours}
                    onChange={(e) => setWeeklyHours(Number(e.target.value))}
                    className="w-full accent-primary"
                  />
                  <div className="flex flex-wrap gap-2">
                    {[5, 10, 15, 20, 30].map((hrs) => (
                      <button
                        key={hrs}
                        type="button"
                        onClick={() => setWeeklyHours(hrs)}
                        className={cn(
                          'rounded border px-2.5 py-1 text-xs',
                          weeklyHours === hrs
                            ? 'border-primary bg-primary/10 font-medium text-primary'
                            : 'border-border text-muted-foreground hover:bg-muted',
                        )}
                      >
                        {hrs}h / wk
                      </button>
                    ))}
                  </div>
                </div>

                {/* Optional Gemini AI Consent */}
                <label className="flex items-start gap-3 rounded-lg border border-border bg-muted/20 p-3.5 text-xs cursor-pointer">
                  <input
                    type="checkbox"
                    checked={aiConsent}
                    onChange={(e) => setAiConsent(e.target.checked)}
                    className="mt-0.5 h-4 w-4 accent-primary"
                  />
                  <div className="space-y-0.5">
                    <div className="font-medium text-foreground">
                      Enable optional AI-assisted explanations (Gemini API)
                    </div>
                    <p className="text-muted-foreground leading-relaxed">
                      Optional and off by default. Core competency scoring, role compatibility,
                      gap analysis, and FutureLab simulations run deterministically on the backend
                      even if this stays unchecked.
                    </p>
                  </div>
                </label>

                {/* Final Profile Review Summary */}
                <div className="rounded-lg border border-border bg-card p-4 text-xs">
                  <div className="mb-3 flex items-center justify-between">
                    <span className="font-semibold text-sm text-foreground">Profile Review</span>
                    <button
                      type="button"
                      onClick={() => setStep(1)}
                      className="text-xs font-medium text-primary hover:underline"
                    >
                      Edit details
                    </button>
                  </div>
                  <dl className="grid gap-y-2.5 sm:grid-cols-2 sm:gap-x-6">
                    <div>
                      <dt className="text-muted-foreground">Academic Background</dt>
                      <dd className="mt-0.5 font-medium text-foreground">
                        {degree} — {branchOrMajor}
                      </dd>
                      <dd className="text-muted-foreground">
                        {institution} ({country}) • {academicStatus}, {graduationYear}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-muted-foreground">Primary Target Role</dt>
                      <dd className="mt-0.5 font-medium text-foreground">
                        {selectedRole?.title || targetRoleSlug}
                      </dd>
                      <dd className="text-muted-foreground">
                        {careerInterests.length > 0
                          ? `Interests: ${careerInterests.join(', ')}`
                          : 'No secondary interests added'}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-muted-foreground">Initial Skill Claims</dt>
                      <dd className="mt-0.5 font-medium text-foreground">
                        {selfReportedSkills.length} catalog{' '}
                        {selfReportedSkills.length === 1 ? 'skill' : 'skills'}
                        {customSkills.length > 0 ? `, ${customSkills.length} custom` : ''}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-muted-foreground">Learning Schedule & AI</dt>
                      <dd className="mt-0.5 font-medium text-foreground">
                        {LEARNING_PREFERENCE_CARDS.find((c) => c.id === learningPreference)?.title}{' '}
                        • {weeklyHours}h/wk
                      </dd>
                      <dd className="text-muted-foreground">
                        AI explanations: {aiConsent ? 'Enabled' : 'Disabled (deterministic only)'}
                      </dd>
                    </div>
                  </dl>
                </div>
              </CardContent>
            </>
          )}

          {/* Error Banner with Retry Support */}
          {submitError && (
            <div className="mx-6 mb-4 flex flex-wrap items-center justify-between gap-2 rounded-md border border-red-500/30 bg-red-500/10 px-3.5 py-2.5 text-xs text-red-700 dark:text-red-300">
              <div className="flex items-start gap-2">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{submitError}</span>
              </div>
              {isRetryableError && (
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={handleSubmit}
                  disabled={submitting}
                >
                  <RefreshCw className="mr-1.5 h-3.5 w-3.5" />
                  Retry Save
                </Button>
              )}
            </div>
          )}

          {/* Navigation Controls */}
          <div className="flex items-center justify-between border-t border-border px-6 py-4">
            <Button
              type="button"
              variant="outline"
              onClick={handleBack}
              disabled={step === 1 || submitting}
            >
              <ArrowLeft className="mr-1.5 h-4 w-4" />
              Back
            </Button>

            {step < 4 ? (
              <Button type="button" onClick={handleContinue}>
                Continue
                <ArrowRight className="ml-1.5 h-4 w-4" />
              </Button>
            ) : (
              <Button type="button" onClick={handleSubmit} disabled={submitting}>
                {submitting ? 'Saving Career Twin...' : 'Complete Setup & Open Workspace'}
                <CheckCircle2 className="ml-1.5 h-4 w-4" />
              </Button>
            )}
          </div>
        </Card>
      </main>
    </div>
  );
}
