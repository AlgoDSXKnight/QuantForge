import React, { useEffect, useState } from 'react';
import { api } from '../api/client';

export function WatchlistsPage() {
  const [watchlists, setWatchlists] = useState<any[]>([]);
  const [name, setName] = useState('');
  const [symbol, setSymbol] = useState('');
  const [exchange, setExchange] = useState('NSE');
  const [activeId, setActiveId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      const data = await api.watchlists();
      setWatchlists(data);
      if (data.length && !activeId) setActiveId(data[0].id);
    } catch (err: any) {
      setError(err.message);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const createWatchlist = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!name.trim()) return;
    try {
      const wl = await api.createWatchlist(name.trim());
      setName('');
      setActiveId(wl.id);
      await load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const addItem = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeId || !symbol.trim()) return;
    setError(null);
    try {
      await api.addWatchlistItem(activeId, symbol.trim(), exchange);
      setSymbol('');
      await load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const active = watchlists.find((w) => w.id === activeId);

  return (
    <div>
      <h2 style={{ marginTop: 0 }}>Watchlists</h2>
      {error && <div className="alert alert-error">{error}</div>}

      <div className="card">
        <form onSubmit={createWatchlist} className="form-row">
          <div className="field">
            <label>New Watchlist Name</label>
            <input
              className="input"
              placeholder="e.g., Nifty 50 Momentum"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>
          <button type="submit" className="btn">Create Watchlist</button>
        </form>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-title">Saved Watchlists</div>
          {!watchlists.length ? (
            <div className="muted">No watchlists yet.</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {watchlists.map((w) => (
                <div key={w.id} style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    style={{ flex: 1, justifyContent: 'space-between' }}
                    onClick={() => setActiveId(w.id)}
                  >
                    <span>{w.name}</span>
                    <span>{w.items?.length ?? 0} symbols</span>
                  </button>
                  <button
                    type="button"
                    className="btn btn-danger"
                    onClick={async () => {
                      await api.deleteWatchlist(w.id);
                      if (activeId === w.id) setActiveId(null);
                      await load();
                    }}
                  >
                    Delete
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-title">{active ? `${active.name} — Symbols` : 'Select a Watchlist'}</div>
          {active && (
            <>
              <form onSubmit={addItem} className="form-row" style={{ marginBottom: 14 }}>
                <div className="field">
                  <label>Symbol</label>
                  <input className="input" value={symbol} onChange={(e) => setSymbol(e.target.value)} placeholder="RELIANCE" />
                </div>
                <div className="field">
                  <label>Exchange</label>
                  <select className="select" value={exchange} onChange={(e) => setExchange(e.target.value)}>
                    <option value="NSE">NSE</option>
                    <option value="BSE">BSE</option>
                    <option value="NFO">NFO</option>
                  </select>
                </div>
                <button type="submit" className="btn">Add Symbol</button>
              </form>
              {!active.items?.length ? (
                <div className="muted">No symbols in this watchlist.</div>
              ) : (
                <table>
                  <thead>
                    <tr>
                      <th>Symbol</th>
                      <th>Exchange</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {active.items.map((item: any) => (
                      <tr key={item.id}>
                        <td>{item.symbol}</td>
                        <td>{item.exchange}</td>
                        <td>
                          <button
                            type="button"
                            className="btn btn-danger"
                            onClick={async () => {
                              await api.removeWatchlistItem(active.id, item.id);
                              await load();
                            }}
                          >
                            Remove
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
