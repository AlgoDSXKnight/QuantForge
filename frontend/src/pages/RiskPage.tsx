import React, { useEffect, useState } from 'react';
import { api } from '../api/client';

export function RiskPage() {
  const [portfolios, setPortfolios] = useState<any[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [risk, setRisk] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.portfolios().then((list) => {
      setPortfolios(list);
      if (list.length) setSelectedId(list[0].id);
    }).catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    setError(null);
    api.portfolioRisk(selectedId).then(setRisk).catch((err) => setError(err.message));
  }, [selectedId]);

  return (
    <div>
      <h2 style={{ marginTop: 0 }}>Portfolio Risk Analytics</h2>
      {error && <div className="alert alert-error">{error}</div>}

      <div className="card">
        <div className="field" style={{ maxWidth: 320 }}>
          <label>Select Portfolio</label>
          <select
            className="select"
            value={selectedId ?? ''}
            onChange={(e) => setSelectedId(Number(e.target.value))}
          >
            {portfolios.map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
        </div>
      </div>

      {risk && (
        <>
          {!risk.data_available && <div className="alert alert-warn">{risk.message}</div>}
          {risk.data_available && (
            <div className="grid-4">
              <div className="card">
                <div className="kpi-label">Annualized Return</div>
                <div className="kpi-value">{risk.annualized_return_percent}%</div>
              </div>
              <div className="card">
                <div className="kpi-label">Annualized Volatility</div>
                <div className="kpi-value">{risk.annualized_volatility_percent}%</div>
              </div>
              <div className="card">
                <div className="kpi-label">Sharpe Ratio</div>
                <div className="kpi-value">{risk.sharpe_ratio ?? 'N/A'}</div>
              </div>
              <div className="card">
                <div className="kpi-label">Sortino Ratio</div>
                <div className="kpi-value">{risk.sortino_ratio ?? 'N/A'}</div>
              </div>
              <div className="card">
                <div className="kpi-label">Max Drawdown</div>
                <div className="kpi-value neg">{risk.max_drawdown_percent}%</div>
              </div>
            </div>
          )}

          {risk.risk_exposure && (
            <div className="card">
              <div className="card-title">Concentration &amp; Risk Exposure</div>
              <div>Top Asset: <strong>{risk.risk_exposure.top_asset ?? 'None'}</strong> ({risk.risk_exposure.max_asset_weight_percent}%)</div>
              <div>HHI Concentration: <strong>{risk.risk_exposure.hhi_concentration}</strong></div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
