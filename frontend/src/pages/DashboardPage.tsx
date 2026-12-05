import React, { useEffect, useState } from 'react';
import { api } from '../api/client';

export function DashboardPage() {
  const [summary, setSummary] = useState<any>(null);
  const [providers, setProviders] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.dashboard(), api.providersStatus()])
      .then(([dash, provs]) => {
        setSummary(dash);
        setProviders(provs);
      })
      .catch((err) => setError(err.message || 'Failed to load dashboard.'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="card">Loading dashboard...</div>;
  if (error) return <div className="alert alert-error">{error}</div>;

  const pnl = summary?.profit_loss ?? 0;

  return (
    <div>
      <h2 style={{ marginTop: 0 }}>Dashboard</h2>
      <div className="grid-4">
        <div className="card">
          <div className="kpi-label">Portfolios</div>
          <div className="kpi-value">{summary?.total_portfolios ?? 0}</div>
        </div>
        <div className="card">
          <div className="kpi-label">Total Invested</div>
          <div className="kpi-value">₹{(summary?.total_invested ?? 0).toFixed(2)}</div>
        </div>
        <div className="card">
          <div className="kpi-label">Current Value</div>
          <div className="kpi-value">₹{(summary?.current_value ?? 0).toFixed(2)}</div>
        </div>
        <div className="card">
          <div className="kpi-label">Total P&amp;L</div>
          <div className={`kpi-value ${pnl >= 0 ? 'pos' : 'neg'}`}>
            ₹{pnl.toFixed(2)} ({(summary?.profit_loss_percent ?? 0).toFixed(2)}%)
          </div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-title">Combined Holdings</div>
          {!summary?.holdings?.length ? (
            <div className="muted">No active holdings yet. Add a portfolio and transaction to begin.</div>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>Asset</th>
                  <th>Qty</th>
                  <th>Avg Buy</th>
                  <th>Invested</th>
                  <th>P&amp;L</th>
                </tr>
              </thead>
              <tbody>
                {summary.holdings.map((h: any) => (
                  <tr key={h.asset_name}>
                    <td>{h.asset_name}</td>
                    <td>{h.quantity}</td>
                    <td>₹{h.average_buy_price.toFixed(2)}</td>
                    <td>₹{h.invested.toFixed(2)}</td>
                    <td className={h.profit_loss >= 0 ? 'pos' : 'neg'}>
                      ₹{h.profit_loss.toFixed(2)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div className="card">
          <div className="card-title">Data Providers Status</div>
          <table>
            <thead>
              <tr>
                <th>Provider</th>
                <th>Configured</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {providers.map((p) => (
                <tr key={p.provider}>
                  <td style={{ textTransform: 'capitalize' }}>{p.provider}</td>
                  <td>{p.configured ? 'Yes' : 'No'}</td>
                  <td>
                    <span className={`badge ${p.connected ? 'badge-green' : 'badge-amber'}`}>
                      {p.connected ? 'Connected' : 'Standby'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
