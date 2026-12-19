import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from 'react';
import axios from 'axios';
import {
  clearStoredTokens,
  fetchCurrentUser,
  getStoredTokens,
  loginUser,
  logoutUser,
  refreshSession,
  registerUser,
} from '@/services/authService';
import type { UserPublic } from '@/types/auth';

interface AuthContextValue {
  user: UserPublic | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  sessionUnavailable: boolean;
  login: (email: string, password: string) => Promise<UserPublic>;
  register: (email: string, password: string, fullName: string) => Promise<UserPublic>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

function isExplicitUnauthorized(err: unknown): boolean {
  return axios.isAxiosError(err) && err.response?.status === 401;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserPublic | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [sessionUnavailable, setSessionUnavailable] = useState<boolean>(false);

  const loadSession = useCallback(async () => {
    setSessionUnavailable(false);
    const { accessToken, refreshToken } = getStoredTokens();
    if (!accessToken && !refreshToken) {
      setUser(null);
      setIsLoading(false);
      return;
    }

    try {
      if (accessToken) {
        const me = await fetchCurrentUser();
        setUser(me);
        setIsLoading(false);
        return;
      }
    } catch (err) {
      if (!isExplicitUnauthorized(err)) {
        // Preserve tokens on temporary 503 / network outage so user is not logged out
        setSessionUnavailable(true);
        setIsLoading(false);
        return;
      }
    }

    if (refreshToken) {
      try {
        const rotated = await refreshSession(refreshToken);
        setUser(rotated.user);
        setIsLoading(false);
        return;
      } catch (err) {
        if (isExplicitUnauthorized(err)) {
          clearStoredTokens();
        } else {
          setSessionUnavailable(true);
        }
      }
    }

    setUser(null);
    setIsLoading(false);
  }, []);

  useEffect(() => {
    void loadSession();
  }, [loadSession]);

  const login = async (email: string, password: string): Promise<UserPublic> => {
    const res = await loginUser({ email, password });
    setSessionUnavailable(false);
    setUser(res.user);
    return res.user;
  };

  const register = async (
    email: string,
    password: string,
    fullName: string,
  ): Promise<UserPublic> => {
    const res = await registerUser({ email, password, full_name: fullName });
    setSessionUnavailable(false);
    setUser(res.user);
    return res.user;
  };

  const logout = async (): Promise<void> => {
    await logoutUser();
    setSessionUnavailable(false);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: Boolean(user),
        isLoading,
        sessionUnavailable,
        login,
        register,
        logout,
        refreshUser: loadSession,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within an AuthProvider');
  return ctx;
}
