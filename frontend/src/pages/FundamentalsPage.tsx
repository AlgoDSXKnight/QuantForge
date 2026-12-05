import React, { useState } from 'react';
import { api } from '../api/client';

const METRIC_FIELDS = [
  ['pe_ratio', 'P/E Ratio'],
  ['pb_ratio', 'P/B Ratio'],
  ['eps', 'EPS'],
  ['roe', 'ROE (%)'],
  ['roce', 'ROCE (%)'],
  ['debt_to_equity', 'Debt-to-Equity'],
  ['current_ratio', 'Current Ratio'],
  ['operating_margin', 'Operating Margin (%)'],
  ['revenue_growth', 'Revenue Growth (%)'],
  ['profit_growth', 'Profit Growth (%)'],
  ['free_cash_flow', 'Free Cash Flow'],
] as const;

export function FundamentalsPage() {
  const [symbol, setSymbol] = useState('INFY');
  const [exchange, setExchange] = useState('NSE');
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const res = await api.fundamentals(symbol, exchange);
      setData(res);
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div>
      <h2 style={{ marginTop: 0 }}>Fundamental Analysis</h2>
      {error && <div className="alert alert-error">{error}</div>}

      <div className="card">
        <form onSubmit={load} className="form-row">
          <div className="field">
            <label>Symbol</label>
            <input className="input" value={symbol} onChange={(e) => setSymbol(e.target.value.toUpperCase())} />
          </div>
          <div className="field">
            <label>Exchange</label>
            <select className="select" value={exchange} onChange={(e) => setExchange(e.target.value)}>
              <option value="NSE">NSE</option>
              <option value="BSE">BSE</option>
            </select>
          </div>
          <button type="submit" className="btn">Fetch Fundamentals</button>
        </form>
      </div>

      {data && (
        <div className="card">
          <div className="card-title">{data.symbol} ({data.exchange}) — Financial Metrics</div>
          {!data.data_available && data.limitation_note && (
            <div className="alert alert-warn">{data.limitation_note}</div>
          )}
          <div className="grid-4">
            {METRIC_FIELDS.map(([key, label]) => {
              const val = data[key];
              return (
                <div key={key} className="card" style={{ marginBottom: 0 }}>
                  <div className="kpi-label">{label}</div>
                  <div className="kpi-value" style={{ fontSize: '1.15rem' }}>
                    {val === null || val === undefined ? (
                      <span className="muted">Unavailable</span>
                    ) : (
                      Number(val).toFixed(2)
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
