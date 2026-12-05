import React, { useState } from 'react';
import { api } from '../api/client';
import { SimpleLineChart } from '../components/SimpleLineChart';

export function BacktestPage() {
  const [symbol, setSymbol] = useState('RELIANCE');
  const [strategy, setStrategy] = useState('sma_crossover');
  const [capital, setCapital] = useState('100000');
  const [commission, setCommission] = useState('0.001');
  const [slippage, setSlippage] = useState('0.0005');
  const [stopLoss, setStopLoss] = useState('0.05');
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);

  const handleRun = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setRunning(true);
    try {
      const res = await api.runBacktest({
        symbol,
        exchange: 'NSE',
        interval: '1d',
        strategy,
        initial_capital: Number(capital),
        commission_pct: Number(commission),
        slippage_pct: Number(slippage),
        stop_loss_pct: stopLoss ? Number(stopLoss) : null,
      });
      setResult(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div>
      <h2 style={{ marginTop: 0 }}>Strategy Backtesting</h2>
      {error && <div className="alert alert-error">{error}</div>}

      <div className="card">
        <form onSubmit={handleRun} className="form-row">
          <div className="field">
            <label>Symbol (Stored History)</label>
            <input className="input" value={symbol} onChange={(e) => setSymbol(e.target.value.toUpperCase())} />
          </div>
          <div className="field">
            <label>Strategy</label>
            <select className="select" value={strategy} onChange={(e) => setStrategy(e.target.value)}>
              <option value="sma_crossover">SMA Crossover</option>
              <option value="rsi_mean_reversion">RSI Mean Reversion</option>
              <option value="bollinger_breakout">Bollinger Breakout</option>
            </select>
          </div>
          <div className="field">
            <label>Initial Capital</label>
            <input type="number" className="input" value={capital} onChange={(e) => setCapital(e.target.value)} />
          </div>
          <div className="field">
            <label>Commission</label>
            <input type="number" step="0.0001" className="input" value={commission} onChange={(e) => setCommission(e.target.value)} />
          </div>
          <div className="field">
            <label>Slippage</label>
            <input type="number" step="0.0001" className="input" value={slippage} onChange={(e) => setSlippage(e.target.value)} />
          </div>
          <div className="field">
            <label>Stop-Loss (e.g. 0.05)</label>
            <input type="number" step="0.01" className="input" value={stopLoss} onChange={(e) => setStopLoss(e.target.value)} />
          </div>
          <button type="submit" className="btn" disabled={running}>
            {running ? 'Running...' : 'Run Backtest'}
          </button>
        </form>
      </div>

      {result && (
        <>
          <div className="grid-4">
            <div className="card">
              <div className="kpi-label">Final Capital</div>
              <div className="kpi-value">₹{result.final_capital.toFixed(2)}</div>
            </div>
            <div className="card">
              <div className="kpi-label">Total Return</div>
              <div className={`kpi-value ${result.total_return_percent >= 0 ? 'pos' : 'neg'}`}>
                {result.total_return_percent}%
              </div>
            </div>
            <div className="card">
              <div className="kpi-label">Benchmark Return</div>
              <div className="kpi-value">{result.benchmark_return_percent}%</div>
            </div>
            <div className="card">
              <div className="kpi-label">Max Drawdown</div>
              <div className="kpi-value neg">{result.max_drawdown_percent}%</div>
            </div>
          </div>

          <div className="card">
            <SimpleLineChart
              title="Equity Curve"
              color="#10b981"
              data={result.equity_curve.map((pt: any) => ({ label: pt.timestamp, value: pt.equity }))}
            />
          </div>
        </>
      )}
    </div>
  );
}
