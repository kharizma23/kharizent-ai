import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, ArrowRight, Lock, Mail, RefreshCw, User } from 'lucide-react';
import { KharizentLogo } from '@/components/brand/KharizentLogo';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { useAuth } from '@/hooks/useAuth';
import { parseApiError } from '@/lib/apiErrors';

export function AuthPage({ initialMode = 'login' }: { initialMode?: 'login' | 'register' }) {
  const [mode, setMode] = useState<'login' | 'register'>(initialMode);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [retryable, setRetryable] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const { login, register } = useAuth();
  const navigate = useNavigate();

  const submitAuth = async () => {
    setError(null);
    setRetryable(false);
    setSubmitting(true);
    try {
      const user =
        mode === 'register'
          ? await register(email.trim(), password, fullName.trim())
          : await login(email.trim(), password);
      navigate(user.onboarding_completed ? '/dashboard' : '/onboarding');
    } catch (err) {
      const parsed = parseApiError(err, 'Authentication failed. Check your credentials.');
      setError(parsed.message);
      setRetryable(parsed.isRetryable);
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    await submitAuth();
  };

  return (
    <div className="mx-auto flex max-w-md flex-col items-center justify-center py-8">
      <Card className="w-full">
        <CardHeader className="space-y-3 text-center">
          <div className="flex justify-center">
            <KharizentLogo size="md" showWordmark={false} />
          </div>
          <div>
            <CardTitle className="text-xl">
              {mode === 'login' ? 'Sign in to KHARIZENT AI' : 'Create your Kharizent Twin'}
            </CardTitle>
            <CardDescription className="mt-1">
              {mode === 'login'
                ? 'Access your persisted competency profile, evidence ledger, and roadmaps.'
                : 'Initialize a private, evidence-backed Personal Career Digital Twin.'}
            </CardDescription>
          </div>
        </CardHeader>

        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 rounded-md border border-border bg-muted/50 p-1">
            <button
              type="button"
              onClick={() => {
                setMode('login');
                setError(null);
              }}
              className={`rounded py-1.5 text-xs font-medium transition-colors ${
                mode === 'login'
                  ? 'bg-card text-foreground shadow-sm'
                  : 'text-muted-foreground hover:text-foreground'
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('register');
                setError(null);
              }}
              className={`rounded py-1.5 text-xs font-medium transition-colors ${
                mode === 'register'
                  ? 'bg-card text-foreground shadow-sm'
                  : 'text-muted-foreground hover:text-foreground'
              }`}
            >
              Register
            </button>
          </div>

          {error && (
            <div
              role="alert"
              className="flex flex-col gap-2 rounded-md border border-red-500/35 bg-red-500/10 p-3 text-xs text-red-700 dark:text-red-300"
            >
              <div className="flex items-start gap-2">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
              {retryable && (
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => void submitAuth()}
                  disabled={submitting}
                  className="h-7 self-start text-xs"
                >
                  <RefreshCw className="h-3 w-3" />
                  Retry
                </Button>
              )}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-3.5">
            {mode === 'register' && (
              <div className="space-y-1.5">
                <label htmlFor="fullName" className="text-xs font-medium text-foreground">
                  Full Name
                </label>
                <div className="relative">
                  <User className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
                  <input
                    id="fullName"
                    type="text"
                    required
                    minLength={2}
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g., Ananya Rao"
                    className="h-9 w-full rounded-md border border-input bg-background pl-9 pr-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  />
                </div>
              </div>
            )}

            <div className="space-y-1.5">
              <label htmlFor="email" className="text-xs font-medium text-foreground">
                Email Address
              </label>
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
                <input
                  id="email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="student@university.edu"
                  className="h-9 w-full rounded-md border border-input bg-background pl-9 pr-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="password" className="text-xs font-medium text-foreground">
                Password {mode === 'register' && '(minimum 8 characters)'}
              </label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
                <input
                  id="password"
                  type="password"
                  required
                  minLength={mode === 'register' ? 8 : 1}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="h-9 w-full rounded-md border border-input bg-background pl-9 pr-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                />
              </div>
            </div>

            <Button type="submit" className="w-full" disabled={submitting}>
              {submitting
                ? 'Authenticating...'
                : mode === 'login'
                  ? 'Sign In'
                  : 'Create Twin Account'}
              <ArrowRight className="h-4 w-4" />
            </Button>
          </form>

          <div className="border-t border-border pt-3 text-center text-xs text-muted-foreground">
            Want to explore a sample workspace without signing in?{' '}
            <Link to="/demo" className="font-medium text-primary hover:underline">
              Explore Demo
            </Link>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
