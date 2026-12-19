import axios from 'axios';

export interface ParsedApiError {
  message: string;
  isRetryable: boolean;
  isDatabaseUnavailable: boolean;
  statusCode?: number;
}

export function parseApiError(err: unknown, fallbackMessage = 'Request failed.'): ParsedApiError {
  if (axios.isAxiosError(err)) {
    if (!err.response) {
      const isTimeout =
        err.code === 'ECONNABORTED' || (err.message ?? '').toLowerCase().includes('timeout');
      return {
        message: isTimeout
          ? 'The request took longer than expected. Your inputs have been preserved—please retry.'
          : 'Temporary network or server interruption. Your inputs have been preserved—check your connection and retry.',
        isRetryable: true,
        isDatabaseUnavailable: !isTimeout,
      };
    }

    const status = err.response.status;
    const data = err.response.data as { detail?: string; retryable?: boolean; error?: string } | undefined;
    const detail = typeof data?.detail === 'string' ? data.detail : fallbackMessage;
    const isDb503 = status === 503 && data?.error === 'database_unavailable';

    return {
      message: detail,
      isRetryable: Boolean(data?.retryable) || status >= 500,
      isDatabaseUnavailable: isDb503,
      statusCode: status,
    };
  }

  return {
    message: fallbackMessage,
    isRetryable: false,
    isDatabaseUnavailable: false,
  };
}
