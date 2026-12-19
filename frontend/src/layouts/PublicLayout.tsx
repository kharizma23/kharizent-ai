import { useState, type ReactNode } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Menu, Moon, Sun, X } from 'lucide-react';
import { KharizentLogo } from '@/components/brand/KharizentLogo';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/hooks/useAuth';
import { useTheme } from '@/hooks/useTheme';

export function PublicLayout({ children }: { children: ReactNode }) {
  const { theme, toggleTheme } = useTheme();
  const { isAuthenticated } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();

  const navItems = [
    { label: 'Features', to: '/#features' },
    { label: 'How It Works', to: '/#how-it-works' },
    { label: 'Demo', to: '/demo' },
    { label: 'About', to: '/about' },
  ];

  const isLanding = location.pathname === '/';

  return (
    <div className="min-h-screen bg-background text-foreground flex flex-col">
      <header className="sticky top-0 z-40 border-b border-border/80 bg-card/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link to="/" className="focus:outline-none">
            <KharizentLogo size="md" />
          </Link>

          <nav aria-label="Public navigation" className="hidden items-center gap-7 md:flex">
            {navItems.map((item) =>
              item.to.startsWith('/#') && isLanding ? (
                <a
                  key={item.label}
                  href={item.to.slice(1)}
                  className="text-sm font-medium text-muted-foreground transition-colors hover:text-foreground"
                >
                  {item.label}
                </a>
              ) : (
                <Link
                  key={item.label}
                  to={item.to}
                  className="text-sm font-medium text-muted-foreground transition-colors hover:text-foreground"
                >
                  {item.label}
                </Link>
              ),
            )}
          </nav>

          <div className="hidden items-center gap-2.5 md:flex">
            <Button
              type="button"
              variant="ghost"
              size="icon"
              onClick={toggleTheme}
              aria-label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
            >
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </Button>

            {isAuthenticated ? (
              <Button asChild size="sm">
                <Link to="/dashboard">Open Dashboard</Link>
              </Button>
            ) : (
              <>
                <Button asChild variant="ghost" size="sm">
                  <Link to="/login">Sign In</Link>
                </Button>
                <Button asChild size="sm">
                  <Link to="/register">Get Started</Link>
                </Button>
              </>
            )}
          </div>

          <div className="flex items-center gap-2 md:hidden">
            <Button
              type="button"
              variant="ghost"
              size="icon"
              onClick={toggleTheme}
              aria-label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
            >
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </Button>
            <Button
              type="button"
              variant="outline"
              size="icon"
              onClick={() => setMobileOpen((prev) => !prev)}
              aria-label="Toggle navigation menu"
            >
              {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </Button>
          </div>
        </div>

        {mobileOpen && (
          <div className="border-t border-border bg-card px-4 py-4 md:hidden">
            <div className="flex flex-col gap-3">
              {navItems.map((item) => (
                <Link
                  key={item.label}
                  to={item.to}
                  onClick={() => setMobileOpen(false)}
                  className="text-sm font-medium text-muted-foreground hover:text-foreground"
                >
                  {item.label}
                </Link>
              ))}
              <div className="flex gap-2 border-t border-border pt-3">
                {isAuthenticated ? (
                  <Button asChild className="w-full" size="sm">
                    <Link to="/dashboard" onClick={() => setMobileOpen(false)}>
                      Open Dashboard
                    </Link>
                  </Button>
                ) : (
                  <>
                    <Button asChild variant="outline" className="flex-1" size="sm">
                      <Link to="/login" onClick={() => setMobileOpen(false)}>
                        Sign In
                      </Link>
                    </Button>
                    <Button asChild className="flex-1" size="sm">
                      <Link to="/register" onClick={() => setMobileOpen(false)}>
                        Get Started
                      </Link>
                    </Button>
                  </>
                )}
              </div>
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">{children}</main>

      <footer className="border-t border-border bg-card/70">
        <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
          <div className="grid gap-8 md:grid-cols-12">
            <div className="space-y-3 md:col-span-5">
              <KharizentLogo size="sm" />
              <p className="max-w-sm text-xs leading-relaxed text-muted-foreground">
                An explainable human potential intelligence and adaptive career evolution platform
                built around your Personal Career Digital Twin.
              </p>
            </div>
            <div className="grid grid-cols-2 gap-6 text-xs md:col-span-7 sm:grid-cols-3">
              <div className="space-y-2">
                <div className="font-semibold text-foreground">Product</div>
                <ul className="space-y-1.5 text-muted-foreground">
                  <li>
                    <Link to="/#features" className="hover:text-foreground">
                      Features
                    </Link>
                  </li>
                  <li>
                    <Link to="/#how-it-works" className="hover:text-foreground">
                      How It Works
                    </Link>
                  </li>
                  <li>
                    <Link to="/demo" className="hover:text-foreground">
                      Interactive Demo
                    </Link>
                  </li>
                </ul>
              </div>
              <div className="space-y-2">
                <div className="font-semibold text-foreground">Platform</div>
                <ul className="space-y-1.5 text-muted-foreground">
                  <li>
                    <Link to="/about" className="hover:text-foreground">
                      About & Methodology
                    </Link>
                  </li>
                  <li>
                    <Link to="/register" className="hover:text-foreground">
                      Build My Career Twin
                    </Link>
                  </li>
                  <li>
                    <Link to="/login" className="hover:text-foreground">
                      Sign In
                    </Link>
                  </li>
                </ul>
              </div>
              <div className="space-y-2">
                <div className="font-semibold text-foreground">Principles</div>
                <ul className="space-y-1.5 text-muted-foreground">
                  <li>Claimed vs. Verified Proof</li>
                  <li>Deterministic Scoring</li>
                  <li>Consent-Gated AI</li>
                </ul>
              </div>
            </div>
          </div>
          <div className="mt-8 flex flex-col items-start justify-between gap-2 border-t border-border pt-6 text-xs text-muted-foreground sm:flex-row sm:items-center">
            <span>KHARIZENT AI — Your potential. Decoded.</span>
            <span>Explainable Career Intelligence</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
