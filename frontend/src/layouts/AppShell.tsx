import { useEffect, useState, type ReactNode } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Activity,
  Bot,
  Briefcase,
  ChevronRight,
  ClipboardCheck,
  Code2,
  Compass,
  Cpu,
  FileSearch,
  FileText,
  FlaskConical,
  GitBranch,
  HelpCircle,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquare,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Route,
  Search,
  ShieldCheck,
  Sliders,
  Sun,
  TrendingUp,
  User,
  X,
  type LucideIcon,
} from 'lucide-react';
import { KharizentLogo } from '@/components/brand/KharizentLogo';
import { DatabaseStatusBanner } from '@/components/common/DatabaseStatusBanner';
import { ModuleSearchModal } from '@/components/common/ModuleSearchModal';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/hooks/useAuth';
import { useTheme } from '@/hooks/useTheme';
import { cn } from '@/lib/utils';
import { fetchHealth, fetchPlatformOverview } from '@/services/apiClient';

interface AppShellProps {
  children: ReactNode;
}

interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
}

const ROUTE_TITLES: Record<string, string> = {
  '/dashboard': 'Dashboard',
  '/my-twin': 'My Career Twin',
  '/twin-core': 'Career Explorer & ProofVault',
  '/futurelab': 'FutureLab & SkillGenome',
  '/career-prep': 'ResumeLens & RoleSync',
  '/pathforge': 'PathForge Roadmap',
  '/assessments': 'Learning & Assessments',
  '/intelligence': 'Growth & Insights',
  '/settings': 'Settings',
  '/onboarding': 'Twin Onboarding',
};

export function AppShell({ children }: AppShellProps) {
  const { theme, toggleTheme } = useTheme();
  const { user, logout } = useAuth();
  const queryClient = useQueryClient();
  const location = useLocation();
  const navigate = useNavigate();
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);

  const healthQuery = useQuery({
    queryKey: ['health'],
    queryFn: fetchHealth,
    refetchInterval: 45000,
    retry: 1,
  });

  const overviewQuery = useQuery({
    queryKey: ['platform-overview'],
    queryFn: fetchPlatformOverview,
    staleTime: 60000,
  });

  useEffect(() => {
    setMobileMenuOpen(false);
  }, [location.pathname, location.search]);

  useEffect(() => {
    const handleShortcut = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setSearchOpen((prev) => !prev);
      }
    };
    window.addEventListener('keydown', handleShortcut);
    return () => window.removeEventListener('keydown', handleShortcut);
  }, []);

  const navGroups: Array<{ label: string; items: NavItem[] }> = [
    {
      label: 'Workspace',
      items: [
        { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
        { to: '/my-twin', label: 'My Career Twin', icon: Cpu },
      ],
    },
    {
      label: 'Career Intelligence',
      items: [
        { to: '/career-prep?tab=resumelens', label: 'ResumeLens', icon: FileSearch },
        { to: '/twin-core?tab=explorer', label: 'Career Explorer', icon: Compass },
        { to: '/career-prep?tab=rolesync', label: 'RoleSync', icon: Briefcase },
        { to: '/futurelab?tab=simulator', label: 'FutureLab', icon: FlaskConical },
        { to: '/futurelab?tab=genome', label: 'SkillGenome', icon: GitBranch },
      ],
    },
    {
      label: 'Learning & Practice',
      items: [
        { to: '/pathforge', label: 'PathForge', icon: Route },
        { to: '/assessments?tab=apticore', label: 'AptiCore', icon: Activity },
        { to: '/assessments?tab=technical', label: 'Technical Assessments', icon: ClipboardCheck },
        { to: '/assessments?tab=codearena', label: 'CodeArena', icon: Code2 },
        { to: '/intelligence?tab=interview', label: 'InterviewLab', icon: MessageSquare },
      ],
    },
    {
      label: 'Growth & Insights',
      items: [
        { to: '/intelligence?tab=growthpulse', label: 'GrowthPulse', icon: TrendingUp },
        { to: '/twin-core?tab=proofvault', label: 'ProofVault', icon: ShieldCheck },
        { to: '/intelligence?tab=copilot', label: 'Career Copilot', icon: Bot },
        { to: '/intelligence?tab=reports', label: 'Career Reports', icon: FileText },
      ],
    },
    {
      label: 'Settings',
      items: [
        { to: '/settings?tab=profile', label: 'Profile', icon: User },
        { to: '/settings?tab=preferences', label: 'Preferences', icon: Sliders },
        { to: '/settings?tab=about', label: 'Help & About', icon: HelpCircle },
      ],
    },
  ];

  const isNavActive = (to: string): boolean => {
    const [targetPath, targetSearch] = to.split('?');
    if (location.pathname !== targetPath) return false;
    if (!targetSearch) return true;
    const targetParams = new URLSearchParams(targetSearch);
    const currentParams = new URLSearchParams(location.search);
    const targetTab = targetParams.get('tab');
    const currentTab = currentParams.get('tab');
    if (currentTab) return currentTab === targetTab;
    // Default first tab when route has no ?tab=
    return (
      (targetPath === '/career-prep' && targetTab === 'resumelens') ||
      (targetPath === '/twin-core' && targetTab === 'explorer') ||
      (targetPath === '/futurelab' && targetTab === 'simulator') ||
      (targetPath === '/assessments' && targetTab === 'technical') ||
      (targetPath === '/intelligence' && targetTab === 'growthpulse') ||
      (targetPath === '/settings' && targetTab === 'profile')
    );
  };

  const currentBreadcrumb = ROUTE_TITLES[location.pathname] ?? 'Workspace';

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen overflow-x-hidden bg-background text-foreground flex">
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 bg-slate-950/50 backdrop-blur-sm lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
          aria-hidden="true"
        />
      )}

      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-50 flex flex-col border-r border-border bg-card transition-all duration-200 lg:static',
          sidebarCollapsed ? 'lg:w-[70px]' : 'lg:w-64',
          mobileMenuOpen ? 'w-64 translate-x-0' : '-translate-x-full lg:translate-x-0',
        )}
        aria-label="Workspace navigation"
      >
        <div className="flex h-14 items-center justify-between border-b border-border px-3.5">
          <Link to="/dashboard" className="min-w-0 focus:outline-none">
            <KharizentLogo showWordmark={!sidebarCollapsed} size="sm" />
          </Link>
          <button
            type="button"
            onClick={() => setMobileMenuOpen(false)}
            className="rounded p-1 text-muted-foreground hover:bg-muted lg:hidden"
            aria-label="Close navigation menu"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav className="flex-1 space-y-4 overflow-y-auto px-2.5 py-4">
          {navGroups.map((group) => (
            <div key={group.label}>
              {!sidebarCollapsed && (
                <div className="mb-1.5 px-2.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                  {group.label}
                </div>
              )}
              <ul className="space-y-0.5">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const active = isNavActive(item.to);
                  return (
                    <li key={item.to}>
                      <Link
                        to={item.to}
                        className={cn(
                          'flex items-center gap-2.5 rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors',
                          active
                            ? 'bg-primary/10 text-primary'
                            : 'text-muted-foreground hover:bg-muted hover:text-foreground',
                          sidebarCollapsed && 'justify-center px-2 py-2',
                        )}
                        title={sidebarCollapsed ? item.label : undefined}
                      >
                        <Icon className="h-4 w-4 shrink-0" />
                        {!sidebarCollapsed && <span className="truncate">{item.label}</span>}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </nav>

        <div className="border-t border-border p-2.5">
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => setSidebarCollapsed((prev) => !prev)}
            className="hidden w-full justify-center lg:flex"
            aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {sidebarCollapsed ? (
              <PanelLeftOpen className="h-4 w-4" />
            ) : (
              <>
                <PanelLeftClose className="h-4 w-4" />
                <span>Collapse Sidebar</span>
              </>
            )}
          </Button>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-3 border-b border-border bg-card/90 px-4 backdrop-blur-md sm:px-6">
          <div className="flex min-w-0 items-center gap-2.5">
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="lg:hidden"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open navigation menu"
            >
              <Menu className="h-4 w-4" />
            </Button>

            <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-xs">
              <Link
                to="/dashboard"
                className="font-medium text-muted-foreground hover:text-foreground"
              >
                KHARIZENT AI
              </Link>
              <ChevronRight className="h-3.5 w-3.5 text-muted-foreground" />
              <span className="truncate font-semibold text-foreground">{currentBreadcrumb}</span>
            </nav>
          </div>

          <div className="flex items-center gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => setSearchOpen(true)}
              className="hidden gap-2 text-muted-foreground sm:inline-flex"
            >
              <Search className="h-3.5 w-3.5" />
              <span className="text-xs">Jump to tool...</span>
              <kbd className="rounded border border-border bg-muted px-1.5 py-0.5 font-mono text-[10px]">
                Ctrl K
              </kbd>
            </Button>
            <Button
              type="button"
              variant="outline"
              size="icon"
              onClick={() => setSearchOpen(true)}
              className="sm:hidden"
              aria-label="Search workspace tools"
            >
              <Search className="h-4 w-4" />
            </Button>

            <Button
              type="button"
              variant="outline"
              size="icon"
              onClick={toggleTheme}
              aria-label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
              title={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
            >
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </Button>

            {user && (
              <div className="flex items-center gap-1.5">
                <Link
                  to="/settings?tab=profile"
                  className="hidden items-center gap-2 rounded-md border border-border bg-muted/40 px-2.5 py-1 hover:bg-muted md:flex"
                >
                  <span className="flex h-5 w-5 items-center justify-center rounded-full bg-primary text-[10px] font-semibold text-primary-foreground">
                    {user.full_name.slice(0, 2).toUpperCase()}
                  </span>
                  <span className="max-w-[130px] truncate text-xs font-medium text-foreground">
                    {user.full_name}
                  </span>
                </Link>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  onClick={handleLogout}
                  aria-label="Sign out"
                  title="Sign out"
                >
                  <LogOut className="h-4 w-4" />
                </Button>
              </div>
            )}
          </div>
        </header>

        <DatabaseStatusBanner
          health={healthQuery.data}
          isError={healthQuery.isError}
          isFetching={healthQuery.isFetching}
          onRetry={async () => {
            const res = await healthQuery.refetch();
            if (res.data?.database.status !== 'unreachable') {
              void queryClient.invalidateQueries();
            }
          }}
        />

        <main className="mx-auto w-full max-w-[1360px] flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {children}
        </main>
      </div>

      <ModuleSearchModal
        open={searchOpen}
        onClose={() => setSearchOpen(false)}
        modules={overviewQuery.data?.modules ?? []}
      />
    </div>
  );
}
