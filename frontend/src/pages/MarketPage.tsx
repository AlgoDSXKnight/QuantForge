import React, { useState } from 'react';
import { api } from '../api/client';
import { SimpleLineChart } from '../components/SimpleLineChart';

export function MarketPage() {
  const [symbol, setSymbol] = useState('RELIANCE');
  const [exchange, setExchange] = useState('NSE');
  const [interval, setInterval] = useState('1d');
  const [startDate, setStartDate] = useState('2026-01-01');
  const [endDate, setEndDate] = useState('2026-11-28');
  const [candles, setCandles] = useState<any[]>([]);
  const [indicators, setIndicators] = useState<any>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const loadStored = async () => {
    setLoading(true);
    setError(null);
    setStatusMsg(null);
    try {
      const data = await api.marketHistory(symbol, exchange, interval);
      setCandles(data);
      if (data.length >= 2) {
        const ta = await api.technicalAnalysis({ symbol, exchange, interval });
        setIndicators(ta.latest);
      } else {
        setIndicators(null);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const ingestFromOpenAlgo = async () => {
    setLoading(true);
    setError(null);
    setStatusMsg(null);
    try {
      const res = await api.ingestHistory({
        symbol,
        exchange,
        interval,
        start_date: startDate,
        end_date: endDate,
      });
      setStatusMsg(
        `Ingested ${res.inserted_count} new candles (valid: ${res.valid_count}, dropped: ${res.dropped_invalid}).`
      );
      await loadStored();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h2 style={{ marginTop: 0 }}>Market Overview &amp; Technical Indicators</h2>
      {error && <div className="alert alert-error">{error}</div>}
      {statusMsg && <div className="alert alert-info">{statusMsg}</div>}

      <div className="card">
        <div className="form-row">
          <div className="field">
            <label>Symbol</label>
            <input className="input" value={symbol} onChange={(e) => setSymbol(e.target.value.toUpperCase())} />
          </div>
          <div className="field">
            <label>Exchange</label>
            <select className="select" value={exchange} onChange={(e) => setExchange(e.target.value)}>
              <option value="NSE">NSE</option>
              <option value="BSE">BSE</option>
              <option value="NFO">NFO</option>
            </select>
          </div>
          <div className="field">
            <label>Interval</label>
            <select className="select" value={interval} onChange={(e) => setInterval(e.target.value)}>
              <option value="1d">1d</option>
              <option value="1h">1h</option>
              <option value="15m">15m</option>
              <option value="5m">5m</option>
              <option value="1m">1m</option>
            </select>
          </div>
          <div className="field">
            <label>Start Date</label>
            <input type="date" className="input" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
          </div>
          <div className="field">
            <label>End Date</label>
            <input type="date" className="input" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
          </div>
          <button type="button" className="btn" onClick={loadStored} disabled={loading}>
            Load Stored
          </button>
          <button type="button" className="btn btn-secondary" onClick={ingestFromOpenAlgo} disabled={loading}>
            Ingest OpenAlgo
          </button>
        </div>
      </div>

      <div className="card">
        <SimpleLineChart
          title={`${symbol} (${exchange} · ${interval}) Close Price`}
          data={candles.map((c) => ({ label: c.timestamp, value: c.close }))}
        />
      </div>

      {indicators && (
        <div className="card">
          <div className="card-title">Latest Technical Indicators (Causal, No Look-Ahead)</div>
          <div className="grid-4">
            <div><div className="kpi-label">SMA (20)</div><div>{indicators.sma_20?.toFixed(2) ?? 'N/A'}</div></div>
            <div><div className="kpi-label">EMA (20)</div><div>{indicators.ema_20?.toFixed(2) ?? 'N/A'}</div></div>
            <div><div className="kpi-label">RSI (14)</div><div>{indicators.rsi_14?.toFixed(2) ?? 'N/A'}</div></div>
            <div><div className="kpi-label">MACD</div><div>{indicators.macd?.toFixed(3) ?? 'N/A'}</div></div>
            <div><div className="kpi-label">BB Upper / Lower</div><div>{indicators.bb_upper?.toFixed(2) ?? 'N/A'} / {indicators.bb_lower?.toFixed(2) ?? 'N/A'}</div></div>
            <div><div className="kpi-label">ATR (14)</div><div>{indicators.atr_14?.toFixed(2) ?? 'N/A'}</div></div>
            <div><div className="kpi-label">VWAP</div><div>{indicators.vwap?.toFixed(2) ?? 'N/A'}</div></div>
            <div><div className="kpi-label">ADX (14)</div><div>{indicators.adx_14?.toFixed(2) ?? 'N/A'}</div></div>
          </div>
        </div>
      )}
    </div>
  );
}
