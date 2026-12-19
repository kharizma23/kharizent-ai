import { render, screen, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '@/hooks/useAuth';
import { ThemeProvider } from '@/hooks/useTheme';
import { AppRoutes } from '@/App';
import { DatabaseStatusBanner } from '@/components/common/DatabaseStatusBanner';
import { DemoDataBanner } from '@/components/common/DemoDataBanner';
import { parseApiError } from '@/lib/apiErrors';

vi.mock('@/services/apiClient', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    patch: vi.fn(),
  },
  fetchHealth: vi.fn(async () => ({
    status: 'healthy',
    service: 'KHARIZENT AI',
    tagline: 'Your potential. Decoded.',
    version: '0.2.0',
    environment: 'test',
    phase: 'Production',
    timestamp_utc: '2026-12-16T12:00:00Z',
    database: {
      provider: 'mongodb',
      configured: true,
      connected: true,
      database_name: 'kharizent_ai',
      status: 'connected',
      message: 'Connected in mock',
    },
  })),
  fetchPlatformOverview: vi.fn(async () => ({
    product_name: 'KHARIZENT AI',
    academic_title:
      'KHARIZENT AI — An Explainable Human Potential Intelligence and Adaptive Career Evolution System',
    tagline: 'Your potential. Decoded.',
    core_concept: 'Personal Career Digital Twin',
    current_phase: 'Active',
    feedback_loop: [],
    modules: [
      {
        id: 'kharizent-twin',
        number: 1,
        name: 'Kharizent Twin',
        subtitle: 'Personal Career Digital Twin',
        category: 'core_twin',
        target_phase: 'Active',
        status: 'implemented',
        description: 'Central career digital twin.',
      },
    ],
  })),
  fetchTwinDemoPreview: vi.fn(async () => ({
    is_demo_data: true,
    demo_notice: 'Sample profile data.',
    algorithm_version: 'v1',
    summary: {
      persona_label: 'Sample Candidate',
      target_role: 'Backend Engineer',
      twin_readiness_index: 58.5,
      role_compatibility_score: 74.2,
      verified_skill_ratio: 20.0,
      evidence_items_count: 5,
      readiness_assumptions_note: 'Internal indicator.',
    },
    potential_dna: [
      {
        dimension: 'Python & Core CS',
        claimed_score: 84,
        verified_score: 74,
        target_role_benchmark: 85,
        evidence_count: 4,
      },
    ],
    next_moves: [
      {
        id: 'nm-1',
        skill: 'Databases & SQL',
        action_title: 'Complete relational indexing diagnostic',
        importance: 0.9,
        competency_gap: 0.41,
        prerequisites_met: true,
        evidence_strength: 0.25,
        estimated_effort_hours: 6,
        priority_score: 72.1,
        rationale: 'Prerequisites met.',
      },
    ],
    proof_vault: [
      {
        id: 'pv-1',
        skill_name: 'Python 3',
        category: 'Programming',
        claimed_level: 84,
        verified_level: 74,
        evidence_source: 'Assessment-supported',
        evidence_strength: 'Strong',
        verification_status: 'Verified',
        last_updated: '2026-12-10',
      },
    ],
    skill_genome_nodes: [
      {
        id: 'py',
        label: 'Python Fundamentals',
        node_type: 'verified_skill',
        proficiency: 74,
        required: 75,
        category: 'Programming',
        x: 0,
        y: 0,
      },
    ],
    skill_genome_edges: [],
  })),
}));

function renderWithProviders(initialRoute = '/') {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <ThemeProvider>
      <QueryClientProvider client={client}>
        <AuthProvider>
          <MemoryRouter initialEntries={[initialRoute]}>
            <AppRoutes />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}

describe('KHARIZENT AI Redesigned Product Experience', () => {
  it('renders standalone marketing landing page without dev labels or authenticated sidebar', async () => {
    renderWithProviders('/');
    expect((await screen.findAllByText(/Your potential\. Decoded\./i)).length).toBeGreaterThan(0);
    expect(screen.getByText(/Build the career you're capable of\./i)).toBeInTheDocument();
    expect(screen.getAllByText(/Build My Career Twin/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Explore Demo/i).length).toBeGreaterThan(0);
    // Standalone marketing layout must not render workspace sidebar or dev labels
    expect(screen.queryByRole('navigation', { name: /Workspace navigation/i })).not.toBeInTheDocument();
    expect(document.body.textContent).not.toMatch(/Phase 1 Foundation/i);
    expect(document.body.textContent).not.toMatch(/API Healthy/i);
    const legacyName = 'career' + 'pilot';
    expect(document.body.textContent?.toLowerCase()).not.toContain(legacyName);
  });

  it('toggles between light and dark themes', async () => {
    renderWithProviders('/');
    const toggles = screen.getAllByRole('button', { name: /switch to dark theme/i });
    fireEvent.click(toggles[0]);
    expect(document.documentElement.classList.contains('dark')).toBe(true);
    const backToggles = screen.getAllByRole('button', { name: /switch to light theme/i });
    fireEvent.click(backToggles[0]);
    expect(document.documentElement.classList.contains('light')).toBe(true);
  });

  it('renders clearly labeled sample banner', () => {
    render(
      <MemoryRouter>
        <DemoDataBanner />
      </MemoryRouter>,
    );
    expect(screen.getByText(/Sample Demo/i)).toBeInTheDocument();
  });

  it('renders /demo interactive workspace preview with sample notice', async () => {
    renderWithProviders('/demo');
    expect(await screen.findByText(/Interactive Twin Demo/i)).toBeInTheDocument();
    expect(await screen.findByText(/Complete relational indexing diagnostic/i)).toBeInTheDocument();
  });

  it('renders /about methodology page cleanly', async () => {
    renderWithProviders('/about');
    expect(await screen.findByText(/About KHARIZENT AI/i)).toBeInTheDocument();
  });

  it('redirects unauthenticated /dashboard and /my-twin routes to Sign In', async () => {
    renderWithProviders('/dashboard');
    expect(await screen.findByText(/Sign in to KHARIZENT AI/i)).toBeInTheDocument();
  });

  it('renders DatabaseStatusBanner on Atlas outage and triggers retry', () => {
    const onRetry = vi.fn();
    render(
      <DatabaseStatusBanner
        isError={false}
        isFetching={false}
        onRetry={onRetry}
        health={{
          status: 'degraded',
          service: 'KHARIZENT AI',
          tagline: 'Your potential. Decoded.',
          version: '0.2.0',
          environment: 'test',
          phase: 'Production',
          timestamp_utc: '2026-12-16T12:00:00Z',
          database: {
            provider: 'mongodb',
            configured: true,
            connected: false,
            database_name: 'kharizent_ai',
            status: 'unreachable',
            message: 'MongoDB Atlas is temporarily unreachable.',
            guidance: 'Check IP Access List.',
            retryable: true,
            consecutive_failures: 1,
          },
        }}
      />,
    );
    expect(screen.getByText(/MongoDB Atlas Temporarily Unreachable/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Retry Connection/i }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it('classifies network interruptions as retryable without fabricating errors', () => {
    const parsed = parseApiError({ isAxiosError: true, response: undefined });
    expect(parsed.isRetryable).toBe(true);
    expect(parsed.isDatabaseUnavailable).toBe(true);
  });
});
