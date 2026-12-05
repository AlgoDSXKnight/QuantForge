import React, { useEffect, useState } from 'react';
import { api } from '../api/client';

export function SettingsPage() {
  const [providers, setProviders] = useState<any[]>([]);
  const [health, setHealth] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.providersStatus(), api.health()])
      .then(([p, h]) => {
        setProviders(p);
        setHealth(h);
      })
      .catch((err) => setError(err.message));
  }, []);

  return (
    <div>
      <h2 style={{ marginTop: 0 }}>Settings &amp; Data Provider Status</h2>
      {error && <div className="alert alert-error">{error}</div>}

      {health && (
        <div className="card">
          <div className="card-title">Backend &amp; Database Health</div>
          <div>Service: <strong>{health.service}</strong> v{health.version}</div>
          <div>Status: <span className="badge badge-green">{health.status}</span></div>
          <div>PostgreSQL: <span className="badge badge-green">{health.database}</span></div>
        </div>
      )}

      <div className="grid-2">
        {providers.map((p) => (
          <div key={p.provider} className="card">
            <div className="card-title" style={{ textTransform: 'capitalize' }}>
              {p.provider} Provider
            </div>
            <div style={{ marginBottom: 8 }}>
              <span className={`badge ${p.connected ? 'badge-green' : 'badge-amber'}`}>
                {p.connected ? 'Connected' : p.configured ? 'Configured (Offline)' : 'Not Configured'}
              </span>
            </div>
            <p className="muted" style={{ fontSize: '0.88rem' }}>{p.message}</p>
            <div style={{ fontSize: '0.84rem' }}>
              <strong>Capabilities:</strong> {p.capabilities.join(', ')}
            </div>
            <div style={{ fontSize: '0.84rem', marginTop: 6 }}>
              <strong>Limitations:</strong>
              <ul>
                {p.limitations.map((lim: string) => (
                  <li key={lim} className="muted">{lim}</li>
                ))}
              </ul>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
