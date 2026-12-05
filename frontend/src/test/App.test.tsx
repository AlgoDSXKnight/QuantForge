import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';
import { SimpleLineChart } from '../components/SimpleLineChart';
import { FundamentalsPage } from '../pages/FundamentalsPage';
import { SettingsPage } from '../pages/SettingsPage';

describe('QuantForge Frontend', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('renders login page when unauthenticated and validates username length', async () => {
    render(<App />);
    expect(screen.getByText(/Sign in to your research workspace/i)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/Username/i), { target: { value: 'ab' } });
    fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: 'StrongPass123!' } });
    fireEvent.click(screen.getByRole('button', { name: /Sign In/i }));

    expect(await screen.findByText(/Username must be at least 3 characters/i)).toBeInTheDocument();
  });

  it('displays Unavailable instead of zero for missing fundamental metrics', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        symbol: 'INFY',
        exchange: 'NSE',
        pe_ratio: null,
        pb_ratio: null,
        eps: null,
        roe: null,
        roce: null,
        debt_to_equity: null,
        current_ratio: null,
        operating_margin: null,
        revenue_growth: null,
        profit_growth: null,
        free_cash_flow: null,
        data_available: false,
        limitation_note: 'Not provided by OpenAlgo or Fenix.',
      }),
    } as Response);

    render(<FundamentalsPage />);
    fireEvent.click(screen.getByRole('button', { name: /Fetch Fundamentals/i }));

    expect(await screen.findByText(/Not provided by OpenAlgo or Fenix/i)).toBeInTheDocument();
    expect(screen.getAllByText('Unavailable').length).toBeGreaterThanOrEqual(5);
  });

  it('renders provider status and backend health on SettingsPage', async () => {
    vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce({
        ok: true,
        json: async () => [
          {
            provider: 'openalgo',
            configured: false,
            connected: false,
            capabilities: ['historical_ohlcv', 'quotes'],
            limitations: ['Requires API key'],
            message: 'OPENALGO_API_KEY is not configured.',
          },
          {
            provider: 'fenix',
            configured: true,
            connected: true,
            capabilities: ['broker_abstraction'],
            limitations: ['No historical OHLCV'],
            message: 'Fenix library available.',
          },
        ],
      } as Response)
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'healthy',
          service: 'QuantForge API',
          version: '0.2.0',
          database: 'connected',
        }),
      } as Response);

    render(<SettingsPage />);
    expect(await screen.findByText(/openalgo Provider/i)).toBeInTheDocument();
    expect(screen.getByText(/fenix Provider/i)).toBeInTheDocument();
    expect(screen.getByText(/QuantForge API/i)).toBeInTheDocument();
  });

  it('renders SimpleLineChart empty state and populated SVG', () => {
    const { rerender } = render(<SimpleLineChart data={[]} />);
    expect(screen.getByText(/Not enough data points/i)).toBeInTheDocument();

    rerender(
      <SimpleLineChart
        title="Test Curve"
        data={[
          { label: '2026-01-01', value: 100 },
          { label: '2026-01-02', value: 110 },
        ]}
      />
    );
    expect(screen.getByText('Test Curve')).toBeInTheDocument();
    expect(screen.getByText(/Max: 110.00/i)).toBeInTheDocument();
  });
});
