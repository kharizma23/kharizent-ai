import type { ReactElement } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { AuthProvider, useAuth } from '@/hooks/useAuth';
import { ThemeProvider } from '@/hooks/useTheme';
import { AppShell } from '@/layouts/AppShell';
import { PublicLayout } from '@/layouts/PublicLayout';
import { AboutPage } from '@/pages/AboutPage';
import { AssessmentsPage } from '@/pages/AssessmentsPage';
import { AuthPage } from '@/pages/AuthPage';
import { DashboardPage } from '@/pages/DashboardPage';
import { FutureLabPage } from '@/pages/FutureLabPage';
import { InterviewAndIntelligencePage } from '@/pages/InterviewAndIntelligencePage';
import { LandingPage } from '@/pages/LandingPage';
import { MyTwinPage } from '@/pages/MyTwinPage';
import { OnboardingPage } from '@/pages/OnboardingPage';
import { PathForgePage } from '@/pages/PathForgePage';
import { ResumeAndRoleSyncPage } from '@/pages/ResumeAndRoleSyncPage';
import { SettingsPage } from '@/pages/SettingsPage';
import { TwinCorePage } from '@/pages/TwinCorePage';
import { WorkspaceDashboardPage } from '@/pages/WorkspaceDashboardPage';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

export function ProtectedWorkspace({
  children,
  withShell = true,
}: {
  children: ReactElement;
  withShell?: boolean;
}) {
  const location = useLocation();
  const { user, isAuthenticated, isLoading, sessionUnavailable, refreshUser } = useAuth();
  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-xs text-muted-foreground">
        Loading your Career Twin...
      </div>
    );
  }
  if (sessionUnavailable) {
    return (
      <div className="min-h-screen flex items-center justify-center px-4">
        <div className="max-w-md rounded-lg border border-amber-500/40 bg-amber-500/5 p-6 text-center text-xs">
          <p className="font-semibold text-foreground">
            Temporary Database or Network Interruption
          </p>
          <p className="mt-1 text-muted-foreground">
            Your session tokens have been preserved. Check your network or MongoDB Atlas IP access
            list and retry.
          </p>
          <button
            type="button"
            onClick={() => void refreshUser()}
            className="mt-4 rounded-md bg-primary px-4 py-2 text-xs font-medium text-primary-foreground hover:bg-primary/90"
          >
            Retry Session Verification
          </button>
        </div>
      </div>
    );
  }
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  if (user && !user.onboarding_completed && location.pathname !== '/onboarding') {
    return <Navigate to="/onboarding" replace />;
  }
  return withShell ? <AppShell>{children}</AppShell> : children;
}

export function AppRoutes() {
  return (
    <Routes>
      {/* Standalone Public Routes (No Authenticated Sidebar) */}
      <Route
        path="/"
        element={
          <PublicLayout>
            <LandingPage />
          </PublicLayout>
        }
      />
      <Route
        path="/demo"
        element={
          <PublicLayout>
            <WorkspaceDashboardPage />
          </PublicLayout>
        }
      />
      <Route
        path="/about"
        element={
          <PublicLayout>
            <AboutPage />
          </PublicLayout>
        }
      />
      <Route
        path="/login"
        element={
          <PublicLayout>
            <div className="px-4 py-10">
              <AuthPage initialMode="login" />
            </div>
          </PublicLayout>
        }
      />
      <Route
        path="/register"
        element={
          <PublicLayout>
            <div className="px-4 py-10">
              <AuthPage initialMode="register" />
            </div>
          </PublicLayout>
        }
      />

      {/* Legacy public route redirects */}
      <Route path="/workspace" element={<Navigate to="/demo" replace />} />
      <Route path="/modules" element={<Navigate to="/about" replace />} />

      {/* Authenticated Workspace Routes */}
      <Route
        path="/dashboard"
        element={
          <ProtectedWorkspace>
            <DashboardPage />
          </ProtectedWorkspace>
        }
      />
      <Route
        path="/onboarding"
        element={
          <ProtectedWorkspace withShell={false}>
            <OnboardingPage />
          </ProtectedWorkspace>
        }
      />
      <Route
        path="/my-twin"
        element={
          <ProtectedWorkspace>
            <MyTwinPage />
          </ProtectedWorkspace>
        }
      />
      <Route
        path="/twin-core"
        element={
          <ProtectedWorkspace>
            <TwinCorePage />
          </ProtectedWorkspace>
        }
      />
      <Route
        path="/futurelab"
        element={
          <ProtectedWorkspace>
            <FutureLabPage />
          </ProtectedWorkspace>
        }
      />
      <Route
        path="/career-prep"
        element={
          <ProtectedWorkspace>
            <ResumeAndRoleSyncPage />
          </ProtectedWorkspace>
        }
      />
      <Route
        path="/pathforge"
        element={
          <ProtectedWorkspace>
            <PathForgePage />
          </ProtectedWorkspace>
        }
      />
      <Route
        path="/assessments"
        element={
          <ProtectedWorkspace>
            <AssessmentsPage />
          </ProtectedWorkspace>
        }
      />
      <Route
        path="/intelligence"
        element={
          <ProtectedWorkspace>
            <InterviewAndIntelligencePage />
          </ProtectedWorkspace>
        }
      />
      <Route
        path="/settings"
        element={
          <ProtectedWorkspace>
            <SettingsPage />
          </ProtectedWorkspace>
        }
      />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <BrowserRouter>
            <AppRoutes />
          </BrowserRouter>
        </AuthProvider>
      </QueryClientProvider>
    </ThemeProvider>
  );
}
