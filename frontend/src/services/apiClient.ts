import axios, { type AxiosRequestConfig } from 'axios';
import type {
  HealthResponse,
  PlatformOverviewResponse,
  TwinDemoPreviewResponse,
} from '@/types/platform';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
const ACCESS_KEY = 'kharizent_access_token';
const REFRESH_KEY = 'kharizent_refresh_token';

export const apiClient = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  timeout: 8000,
  headers: {
    'Content-Type': 'application/json',
  },
});

let refreshPromise: Promise<string | null> | null = null;

async function rotateTokenOnce(): Promise<string | null> {
  if (typeof window === 'undefined') return null;
  const refreshToken = window.localStorage.getItem(REFRESH_KEY);
  if (!refreshToken) return null;

  if (!refreshPromise) {
    refreshPromise = axios
      .post<{ access_token: string; refresh_token: string }>(
        `${API_BASE_URL}/api/v1/auth/refresh`,
        { refresh_token: refreshToken },
        { timeout: 6000 },
      )
      .then((res) => {
        window.localStorage.setItem(ACCESS_KEY, res.data.access_token);
        window.localStorage.setItem(REFRESH_KEY, res.data.refresh_token);
        return res.data.access_token;
      })
      .catch(() => {
        window.localStorage.removeItem(ACCESS_KEY);
        window.localStorage.removeItem(REFRESH_KEY);
        return null;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

if (typeof apiClient.interceptors?.response?.use === 'function') {
  apiClient.interceptors.response.use(
    (response) => response,
    async (error) => {
      const originalRequest = error?.config as
        | (AxiosRequestConfig & { _retry?: boolean })
        | undefined;
      const url = originalRequest?.url ?? '';
      const isAuthRoute =
        url.includes('/auth/login') ||
        url.includes('/auth/register') ||
        url.includes('/auth/refresh');

      if (
        error?.response?.status === 401 &&
        originalRequest &&
        !originalRequest._retry &&
        !isAuthRoute
      ) {
        originalRequest._retry = true;
        const newAccess = await rotateTokenOnce();
        if (newAccess) {
          originalRequest.headers = {
            ...(originalRequest.headers ?? {}),
            Authorization: `Bearer ${newAccess}`,
          };
          return apiClient.request(originalRequest);
        }
      }
      return Promise.reject(error);
    },
  );
}

export async function fetchHealth(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>('/health');
  return data;
}

export async function verifyAiConnectivity(): Promise<import('@/types/platform').AiServiceHealth> {
  const { data } = await apiClient.post('/health/ai/verify', {}, { timeout: 25000 });
  return data;
}

export async function fetchPlatformOverview(): Promise<PlatformOverviewResponse> {
  const { data } = await apiClient.get<PlatformOverviewResponse>('/platform/overview');
  return data;
}

export async function fetchTwinDemoPreview(): Promise<TwinDemoPreviewResponse> {
  const { data } = await apiClient.get<TwinDemoPreviewResponse>('/twin/demo-preview');
  return data;
}
