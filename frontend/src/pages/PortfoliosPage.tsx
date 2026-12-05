import React, { useEffect, useState } from 'react';
import { api } from '../api/client';

export function PortfoliosPage() {
  const [portfolios, setPortfolios] = useState<any[]>([]);
  const [transactions, setTransactions] = useState<any[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [holdings, setHoldings] = useState<any[]>([]);
  const [newName, setNewName] = useState('');
  const [txForm, setTxForm] = useState({
    asset_name: '',
    transaction_type: 'BUY' as 'BUY' | 'SELL',
    quantity: '10',
    price: '100',
  });
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const loadAll = async () => {
    setLoading(true);
    try {
      const [p, t] = await Promise.all([api.portfolios(), api.transactions()]);
      setPortfolios(p);
      setTransactions(t);
      if (p.length && !selectedId) {
        setSelectedId(p[0].id);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  useEffect(() => {
    if (!selectedId) {
      setHoldings([]);
      return;
    }
    api.portfolioHoldings(selectedId).then(setHoldings).catch(() => setHoldings([]));
  }, [selectedId, transactions]);

  const handleCreatePortfolio = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!newName.trim()) return;
    try {
      const created = await api.createPortfolio(newName.trim());
      setNewName('');
      setSelectedId(created.id);
      await loadAll();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleCreateTx = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedId) return;
    setError(null);
    try {
      await api.createTransaction({
        asset_name: txForm.asset_name.trim().toUpperCase(),
        transaction_type: txForm.transaction_type,
        quantity: Number(txForm.quantity),
        price: Number(txForm.price),
        portfolio_id: selectedId,
      });
      setTxForm({ ...txForm, asset_name: '' });
      await loadAll();
    } catch (err: any) {
      setError(err.message);
    }
  };

  if (loading) return <div className="card">Loading portfolios...</div>;

  return (
    <div>
      <h2 style={{ marginTop: 0 }}>Portfolios &amp; Transactions</h2>
      {error && <div className="alert alert-error">{error}</div>}

      <div className="card">
        <div className="card-title">Create Portfolio</div>
        <form onSubmit={handleCreatePortfolio} className="form-row">
          <div className="field">
            <label>Portfolio Name</label>
            <input
              className="input"
              placeholder="e.g., Core Indian Equities"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
            />
          </div>
          <button type="submit" className="btn">Create Portfolio</button>
        </form>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-title">Your Portfolios</div>
          {!portfolios.length ? (
            <div className="muted">No portfolios created yet.</div>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {portfolios.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        onClick={() => setSelectedId(p.id)}
                      >
                        {p.name} {selectedId === p.id ? '✓' : ''}
                      </button>
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-danger"
                        onClick={async () => {
                          await api.deletePortfolio(p.id);
                          if (selectedId === p.id) setSelectedId(null);
                          await loadAll();
                        }}
                      >
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div className="card">
          <div className="card-title">Record Transaction {selectedId ? `(Portfolio #${selectedId})` : ''}</div>
          {!selectedId ? (
            <div className="muted">Select or create a portfolio first.</div>
          ) : (
            <form onSubmit={handleCreateTx} className="form-row">
              <div className="field">
                <label>Symbol</label>
                <input
                  className="input"
                  placeholder="INFY"
                  value={txForm.asset_name}
                  onChange={(e) => setTxForm({ ...txForm, asset_name: e.target.value })}
                  required
                />
              </div>
              <div className="field">
                <label>Type</label>
                <select
                  className="select"
                  value={txForm.transaction_type}
                  onChange={(e) => setTxForm({ ...txForm, transaction_type: e.target.value as 'BUY' | 'SELL' })}
                >
                  <option value="BUY">BUY</option>
                  <option value="SELL">SELL</option>
                </select>
              </div>
              <div className="field">
                <label>Qty</label>
                <input
                  type="number"
                  step="any"
                  min="0.0001"
                  className="input"
                  value={txForm.quantity}
                  onChange={(e) => setTxForm({ ...txForm, quantity: e.target.value })}
                  required
                />
              </div>
              <div className="field">
                <label>Price</label>
                <input
                  type="number"
                  step="any"
                  min="0.0001"
                  className="input"
                  value={txForm.price}
                  onChange={(e) => setTxForm({ ...txForm, price: e.target.value })}
                  required
                />
              </div>
              <button type="submit" className="btn">Add Transaction</button>
            </form>
          )}
        </div>
      </div>

      <div className="card">
        <div className="card-title">Selected Portfolio Holdings</div>
        {!holdings.length ? (
          <div className="muted">No active holdings for this portfolio.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Symbol</th>
                <th>Quantity</th>
                <th>Avg Buy</th>
                <th>Invested</th>
                <th>Current Price</th>
                <th>P&amp;L</th>
              </tr>
            </thead>
            <tbody>
              {holdings.map((h) => (
                <tr key={h.asset_name}>
                  <td>{h.asset_name}</td>
                  <td>{h.quantity}</td>
                  <td>₹{h.average_buy_price.toFixed(2)}</td>
                  <td>₹{h.invested.toFixed(2)}</td>
                  <td>₹{h.current_price.toFixed(2)}</td>
                  <td className={h.profit_loss >= 0 ? 'pos' : 'neg'}>
                    ₹{h.profit_loss.toFixed(2)} ({h.profit_loss_percent.toFixed(2)}%)
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
