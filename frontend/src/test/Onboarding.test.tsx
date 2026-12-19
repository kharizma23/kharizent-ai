import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ProtectedWorkspace } from '@/App';
import { ThemeProvider } from '@/hooks/useTheme';
import { OnboardingPage } from '@/pages/OnboardingPage';

const mockRefreshUser = vi.fn(async () => {});
const mockUseAuth = vi.fn();

vi.mock('@/hooks/useAuth', () => ({
  useAuth: () => mockUseAuth(),
}));

const mockSubmitOnboarding = vi.fn();
const mockFetchMyProfile = vi.fn();

vi.mock('@/services/authService', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/services/authService')>();
  return {
    ...actual,
    submitOnboarding: (...args: unknown[]) => mockSubmitOnboarding(...args),
    fetchMyProfile: () => mockFetchMyProfile(),
  };
});

const mockSearchInstitutions = vi.fn();

vi.mock('@/services/twinService', () => ({
  searchInstitutions: (params: { q?: string; country?: string; limit?: number; offset?: number }) =>
    mockSearchInstitutions(params),
  fetchQualifications: vi.fn(async () => ({
    countries: ['India', 'United States', 'Other / International'],
    academic_statuses: ['3rd Year Student', '4th / Final Year Student', 'Recent Graduate'],
    degrees: [
      {
        id: 'btech',
        label: 'B.Tech (Bachelor of Technology)',
        category: 'Engineering',
        specializations: ['Computer Science & Engineering', 'Electronics & Communication'],
      },
      {
        id: 'bcom',
        label: 'B.Com (Bachelor of Commerce)',
        category: 'Commerce',
        specializations: ['Accounting & Finance', 'Banking & Insurance'],
      },
    ],
  })),
  fetchCareerCatalog: vi.fn(async () => ({
    roles: [
      {
        slug: 'backend-engineer',
        title: 'Backend Engineer',
        category: 'Software Engineering',
        summary: 'Designs reliable APIs and databases.',
        requirements: [{ skill_id: 'python', required_level: 80, importance: 0.9 }],
      },
      {
        slug: 'business-analyst',
        title: 'Business Analyst',
        category: 'Analytics & Product',
        summary: 'Translates business questions into structured SQL and KPI models.',
        requirements: [{ skill_id: 'sql', required_level: 75, importance: 0.9 }],
      },
    ],
  })),
  fetchSkillCatalog: vi.fn(async () => ({
    skills: [
      { id: 'python', name: 'Python', category: 'Programming', aliases: ['py'], prerequisites: [] },
      { id: 'sql', name: 'SQL', category: 'Databases', aliases: ['postgres'], prerequisites: [] },
      { id: 'git', name: 'Git', category: 'Tooling', aliases: [], prerequisites: [] },
    ],
    count: 3,
  })),
}));

function renderWizard(initialRoute = '/onboarding') {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <ThemeProvider>
      <QueryClientProvider client={client}>
        <MemoryRouter initialEntries={[initialRoute]}>
          <Routes>
            <Route path="/onboarding" element={<OnboardingPage />} />
            <Route
              path="/dashboard"
              element={
                <ProtectedWorkspace>
                  <div>Dashboard Content</div>
                </ProtectedWorkspace>
              }
            />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}

describe('Intelligent 4-Step Onboarding Wizard', () => {
  beforeEach(() => {
    sessionStorage.clear();
    vi.clearAllMocks();
    mockUseAuth.mockReturnValue({
      user: {
        id: 'u-1',
        email: 'student@kharizent.edu',
        full_name: 'Ananya Rao',
        role: 'student',
        onboarding_completed: false,
      },
      isAuthenticated: true,
      isLoading: false,
      sessionUnavailable: false,
      refreshUser: mockRefreshUser,
    });
    mockFetchMyProfile.mockResolvedValue({
      user_id: 'u-1',
      country: 'India',
      institution: null,
      institution_is_custom: false,
      degree: null,
      branch_or_major: null,
      academic_status: '4th / Final Year Student',
      graduation_year: null,
      target_role_slug: null,
      career_interests: [],
      self_reported_skills: [],
      custom_skills: [],
      weekly_learning_hours: 10,
      learning_preference: 'balanced',
      ai_processing_consent: false,
      onboarding_completed: false,
    });
    mockSearchInstitutions.mockImplementation(async ({ q }: { q?: string }) => {
      const all = [
        {
          id: 'nit-trichy',
          name: 'National Institute of Technology Tiruchirappalli',
          abbreviation: 'NITT',
          city: 'Tiruchirappalli',
          district: 'Tiruchirappalli',
          state: 'Tamil Nadu',
          country: 'India',
          institution_type: 'Institute of National Importance',
        },
      ];
      const filtered = q
        ? all.filter(
            (i) =>
              i.name.toLowerCase().includes(q.toLowerCase()) ||
              i.abbreviation.toLowerCase().includes(q.toLowerCase()),
          )
        : all;
      return {
        items: filtered,
        total: filtered.length,
        offset: 0,
        limit: 15,
        has_more: false,
        provenance: {
          source: 'Verified Starter Directory',
          coverage: 'Starter Indian directory subset',
          updated_at: '2026-12-16',
        },
      };
    });
    mockSubmitOnboarding.mockResolvedValue({ onboarding_completed: true });
  });

  it('redirects incomplete users from protected workspace routes to /onboarding', async () => {
    renderWizard('/dashboard');
    expect(await screen.findByText(/Configure your Career Digital Twin/i)).toBeInTheDocument();
    expect(screen.queryByText('Dashboard Content')).not.toBeInTheDocument();
  });

  it('supports validation, custom institution, degree-adapted specs, empty baseline, and submission', async () => {
    const { unmount } = renderWizard('/onboarding');

    expect(await screen.findByText(/1\. Academic Background/i)).toBeInTheDocument();

    // Validation blocks blank Step 1 Continue
    fireEvent.click(screen.getByRole('button', { name: /Continue/i }));
    expect(
      await screen.findByText(/Select your institution or enter a custom name/i),
    ).toBeInTheDocument();

    // Use institution combobox -> select "My institution is not listed"
    const instInput = screen.getByRole('combobox', { name: /Institution \/ University/i });
    fireEvent.focus(instInput);
    fireEvent.mouseDown(await screen.findByText(/My institution is not listed/i));

    const customInstInput = await screen.findByLabelText(/Institution \/ University \(Custom Entry\)/i);
    fireEvent.change(customInstInput, { target: { value: 'St. Xavier Commerce Institute' } });

    // Select B.Com degree -> verifies Commerce specialization options appear instead of Engineering
    const degreeInput = screen.getByRole('combobox', { name: /Degree \/ Qualification/i });
    fireEvent.focus(degreeInput);
    fireEvent.mouseDown(await screen.findByText('B.Com (Bachelor of Commerce)'));

    const specInput = screen.getByRole('combobox', { name: /Branch \/ Specialization/i });
    fireEvent.focus(specInput);
    expect(await screen.findByText('Accounting & Finance')).toBeInTheDocument();
    expect(screen.queryByText('Computer Science & Engineering')).not.toBeInTheDocument();
    fireEvent.mouseDown(screen.getByText('Accounting & Finance'));

    // Advance to Step 2 (Career Goals)
    fireEvent.click(screen.getByRole('button', { name: /Continue/i }));
    expect(await screen.findByText(/2\. Career Goals/i)).toBeInTheDocument();
    expect(screen.queryByLabelText('Selected interests')).not.toBeInTheDocument();

    const roleInput = screen.getByRole('combobox', { name: /Primary Target Role/i });
    fireEvent.focus(roleInput);
    fireEvent.mouseDown(await screen.findByText('Business Analyst'));
    expect(await screen.findByText(/Translates business questions/i)).toBeInTheDocument();

    // Advance to Step 3 (Skills & Competency Baseline) — must start empty
    fireEvent.click(screen.getByRole('button', { name: /Continue/i }));
    expect(await screen.findByText(/3\. Skills & Competency Baseline/i)).toBeInTheDocument();
    expect(screen.getByText(/Selected Normalized Skills \(0\)/i)).toBeInTheDocument();

    // Add SQL and Python, remove Python, add Custom Skill
    fireEvent.click(await screen.findByRole('button', { name: /SQL/i }));
    fireEvent.click(screen.getByRole('button', { name: /Python/i }));
    expect(screen.getByText(/Selected Normalized Skills \(2\)/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Remove skill Python/i }));
    expect(screen.getByText(/Selected Normalized Skills \(1\)/i)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/Additional Custom Skills/i), {
      target: { value: 'Tally Prime' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Add Custom/i }));

    // Simulate page refresh (unmount & remount) -> draft should restore Step 3 & selections
    unmount();
    renderWizard('/onboarding');
    expect(await screen.findByText(/3\. Skills & Competency Baseline/i)).toBeInTheDocument();
    expect(screen.getByText(/Selected Normalized Skills \(1\)/i)).toBeInTheDocument();
    expect(screen.getByText('Tally Prime')).toBeInTheDocument();

    // Advance to Step 4 (Preferences, AI Consent & Review)
    fireEvent.click(screen.getByRole('button', { name: /Continue/i }));
    expect(await screen.findByText(/4\. Learning Preferences, AI Consent & Review/i)).toBeInTheDocument();

    // Gemini consent must start unchecked
    const consentCheckbox = screen.getByRole('checkbox');
    expect(consentCheckbox).not.toBeChecked();

    // Choose Hands-On card & 15h preset
    fireEvent.click(screen.getByRole('radio', { name: /Hands-On Coding & Diagnostics/i }));
    fireEvent.click(screen.getByRole('button', { name: '15h / wk' }));

    // Submit onboarding
    fireEvent.click(screen.getByRole('button', { name: /Complete Setup & Open Workspace/i }));

    await waitFor(() => {
      expect(mockSubmitOnboarding).toHaveBeenCalledTimes(1);
    });

    expect(mockSubmitOnboarding).toHaveBeenCalledWith({
      country: 'India',
      institution: 'St. Xavier Commerce Institute',
      institution_is_custom: true,
      degree: 'B.Com (Bachelor of Commerce)',
      branch_or_major: 'Accounting & Finance',
      academic_status: '4th / Final Year Student',
      graduation_year: 2027,
      target_role_slug: 'business-analyst',
      career_interests: [],
      self_reported_skills: ['SQL'],
      custom_skills: ['Tally Prime'],
      weekly_learning_hours: 15,
      learning_preference: 'hands_on',
      ai_processing_consent: false,
    });
  });
});
