import { apiClient } from '@/services/apiClient';
import type {
  AuthenticatedDashboardState,
  OnboardingPayload,
  StudentProfile,
  TokenPairResponse,
  UserPublic,
} from '@/types/auth';

const ACCESS_KEY = 'kharizent_access_token';
const REFRESH_KEY = 'kharizent_refresh_token';

export function getStoredTokens(): { accessToken: string | null; refreshToken: string | null } {
  if (typeof window === 'undefined') return { accessToken: null, refreshToken: null };
  return {
    accessToken: window.localStorage.getItem(ACCESS_KEY),
    refreshToken: window.localStorage.getItem(REFRESH_KEY),
  };
}

export function storeTokens(accessToken: string, refreshToken: string): void {
  window.localStorage.setItem(ACCESS_KEY, accessToken);
  window.localStorage.setItem(REFRESH_KEY, refreshToken);
}

export function clearStoredTokens(): void {
  window.localStorage.removeItem(ACCESS_KEY);
  window.localStorage.removeItem(REFRESH_KEY);
}

export function authHeader(): Record<string, string> {
  const { accessToken } = getStoredTokens();
  return accessToken ? { Authorization: `Bearer ${accessToken}` } : {};
}

export async function registerUser(payload: {
  email: string;
  password: string;
  full_name: string;
}): Promise<TokenPairResponse> {
  const { data } = await apiClient.post<TokenPairResponse>('/auth/register', payload);
  storeTokens(data.access_token, data.refresh_token);
  return data;
}

export async function loginUser(payload: {
  email: string;
  password: string;
}): Promise<TokenPairResponse> {
  const { data } = await apiClient.post<TokenPairResponse>('/auth/login', payload);
  storeTokens(data.access_token, data.refresh_token);
  return data;
}

export async function refreshSession(refreshToken: string): Promise<TokenPairResponse> {
  const { data } = await apiClient.post<TokenPairResponse>('/auth/refresh', {
    refresh_token: refreshToken,
  });
  storeTokens(data.access_token, data.refresh_token);
  return data;
}

export async function logoutUser(): Promise<void> {
  const { refreshToken } = getStoredTokens();
  try {
    if (refreshToken) {
      await apiClient.post('/auth/logout', { refresh_token: refreshToken });
    }
  } finally {
    clearStoredTokens();
  }
}

export async function fetchCurrentUser(): Promise<UserPublic> {
  const { data } = await apiClient.get<UserPublic>('/auth/me', { headers: authHeader() });
  return data;
}

export async function fetchMyProfile(): Promise<StudentProfile> {
  const { data } = await apiClient.get<StudentProfile>('/profile/me', {
    headers: authHeader(),
  });
  return data;
}

export async function submitOnboarding(payload: OnboardingPayload): Promise<StudentProfile> {
  const { data } = await apiClient.put<StudentProfile>('/profile/onboarding', payload, {
    headers: authHeader(),
  });
  return data;
}

export async function fetchDashboardState(): Promise<AuthenticatedDashboardState> {
  const { data } = await apiClient.get<AuthenticatedDashboardState>('/profile/dashboard-state', {
    headers: authHeader(),
  });
  return data;
}
