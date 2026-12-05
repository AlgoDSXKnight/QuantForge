const API_BASE = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export function getStoredToken(): string | null {
  return localStorage.getItem('qf_token');
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem('qf_token', token);
  } else {
    localStorage.removeItem('qf_token');
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  if (!(options.body instanceof URLSearchParams) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      message = body.detail || body.error || body.message || message;
    } catch {
      // ignore json parse failure
    }
    throw new ApiError(message, res.status);
  }

  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string; service: string; version: string; database: string }>('/health'),

  register: (username: string, email: string, password: string) =>
    request<{ id: number; username: string; email: string }>('/users/', {
      method: 'POST',
      body: JSON.stringify({ username, email, password }),
    }),

  login: (username: string, password: string) => {
    const form = new URLSearchParams();
    form.append('username', username);
    form.append('password', password);
    return request<{ access_token: string; token_type: string }>('/users/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: form,
    });
  },

  me: () => request<{ id: number; username: string; email: string; created_at: string }>('/users/me'),

  dashboard: () => request<any>('/dashboard/'),
  dashboardPortfolios: () => request<any[]>('/dashboard/portfolios'),

  portfolios: () => request<any[]>('/portfolios/'),
  createPortfolio: (name: string) =>
    request<any>('/portfolios/', { method: 'POST', body: JSON.stringify({ name }) }),
  deletePortfolio: (id: number) => request<any>(`/portfolios/${id}`, { method: 'DELETE' }),
  portfolioHoldings: (id: number) => request<any[]>(`/holdings/${id}`),
  portfolioRisk: (id: number) => request<any>(`/analytics/portfolio/${id}/risk`),

  transactions: () => request<any[]>('/transactions/'),
  createTransaction: (payload: {
    asset_name: string;
    transaction_type: 'BUY' | 'SELL';
    quantity: number;
    price: number;
    portfolio_id: number;
  }) => request<any>('/transactions/', { method: 'POST', body: JSON.stringify(payload) }),
  deleteTransaction: (id: number) => request<any>(`/transactions/${id}`, { method: 'DELETE' }),

  watchlists: () => request<any[]>('/watchlists/'),
  createWatchlist: (name: string) =>
    request<any>('/watchlists/', { method: 'POST', body: JSON.stringify({ name }) }),
  deleteWatchlist: (id: number) => request<any>(`/watchlists/${id}`, { method: 'DELETE' }),
  addWatchlistItem: (id: number, symbol: string, exchange = 'NSE', notes?: string) =>
    request<any>(`/watchlists/${id}/items`, {
      method: 'POST',
      body: JSON.stringify({ symbol, exchange, notes }),
    }),
  removeWatchlistItem: (wlId: number, itemId: number) =>
    request<any>(`/watchlists/${wlId}/items/${itemId}`, { method: 'DELETE' }),

  providersStatus: () => request<any[]>('/market-data/providers/status'),
  marketHistory: (symbol: string, exchange = 'NSE', interval = '1d') =>
    request<any[]>(`/market-data/history?symbol=${encodeURIComponent(symbol)}&exchange=${encodeURIComponent(exchange)}&interval=${encodeURIComponent(interval)}`),
  ingestHistory: (payload: {
    symbol: string;
    exchange: string;
    interval: string;
    start_date: string;
    end_date: string;
  }) => request<any>('/market-data/history/ingest', { method: 'POST', body: JSON.stringify(payload) }),
  marketQuote: (symbol: string, exchange = 'NSE') =>
    request<any>(`/market-data/quotes?symbol=${encodeURIComponent(symbol)}&exchange=${encodeURIComponent(exchange)}`),
  fundamentals: (symbol: string, exchange = 'NSE') =>
    request<any>(`/market-data/fundamentals?symbol=${encodeURIComponent(symbol)}&exchange=${encodeURIComponent(exchange)}`),

  technicalAnalysis: (payload: { symbol?: string; exchange?: string; interval?: string; bars?: any[] }) =>
    request<any>('/analytics/technical', { method: 'POST', body: JSON.stringify(payload) }),
  portfolioMetrics: (payload: any) =>
    request<any>('/analytics/portfolio/metrics', { method: 'POST', body: JSON.stringify(payload) }),

  runBacktest: (payload: any) =>
    request<any>('/backtest/run', { method: 'POST', body: JSON.stringify(payload) }),

  mlModels: () => request<any[]>('/ml/models'),
  mlTrain: (payload: any) => request<any>('/ml/train', { method: 'POST', body: JSON.stringify(payload) }),
  mlPredict: (payload: any) => request<any>('/ml/predict', { method: 'POST', body: JSON.stringify(payload) }),

  upstoxStatus: () => request<any>('/upstox/status'),
};
