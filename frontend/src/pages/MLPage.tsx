import React, { useEffect, useState } from 'react';
import { api } from '../api/client';

export function MLPage() {
  const [symbol, setSymbol] = useState('RELIANCE');
  const [modelType, setModelType] = useState('random_forest');
  const [taskType, setTaskType] = useState('regression');
  const [models, setModels] = useState<any[]>([]);
  const [prediction, setPrediction] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const loadModels = () => api.mlModels().then(setModels).catch(() => {});

  useEffect(() => {
    loadModels();
  }, []);

  const handleTrain = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await api.mlTrain({ symbol, exchange: 'NSE', interval: '1d', model_type: modelType, task_type: taskType });
      await loadModels();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handlePredict = async (modelId: string, sym: string) => {
    setError(null);
    try {
      const res = await api.mlPredict({ model_id: modelId, symbol: sym, exchange: 'NSE', interval: '1d' });
      setPrediction(res);
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div>
      <h2 style={{ marginTop: 0 }}>Machine Learning Research</h2>
      <div className="alert alert-info">
        Chronological validation (TimeSeriesSplit) with strictly lagged features to prevent data leakage.
        Predictions are probabilistic research outputs, never guaranteed returns.
      </div>
      {error && <div className="alert alert-error">{error}</div>}

      <div className="card">
        <form onSubmit={handleTrain} className="form-row">
          <div className="field">
            <label>Symbol</label>
            <input className="input" value={symbol} onChange={(e) => setSymbol(e.target.value.toUpperCase())} />
          </div>
          <div className="field">
            <label>Task Type</label>
            <select className="select" value={taskType} onChange={(e) => setTaskType(e.target.value)}>
              <option value="regression">Regression (Next-Bar Return)</option>
              <option value="classification">Classification (Direction)</option>
            </select>
          </div>
          <div className="field">
            <label>Model</label>
            <select className="select" value={modelType} onChange={(e) => setModelType(e.target.value)}>
              <option value="random_forest">Random Forest</option>
              <option value="gradient_boosting">Gradient Boosting</option>
              <option value={taskType === 'regression' ? 'linear_regression' : 'logistic_regression'}>
                {taskType === 'regression' ? 'Linear (Ridge)' : 'Logistic Regression'}
              </option>
            </select>
          </div>
          <button type="submit" className="btn" disabled={busy}>
            {busy ? 'Training...' : 'Train Model'}
          </button>
        </form>
      </div>

      {prediction && (
        <div className="card">
          <div className="card-title">Latest Prediction ({prediction.model_id})</div>
          <div>Direction: <strong>{prediction.predicted_direction}</strong></div>
          <div>Value: <strong>{prediction.prediction}</strong></div>
          {prediction.confidence !== null && <div>Confidence: <strong>{(prediction.confidence * 100).toFixed(1)}%</strong></div>}
          <div className="muted" style={{ marginTop: 8, fontSize: '0.84rem' }}>{prediction.disclaimer}</div>
        </div>
      )}

      <div className="card">
        <div className="card-title">Trained Model Registry</div>
        {!models.length ? (
          <div className="muted">No trained models yet. Ingest market history first, then train a model.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Model ID</th>
                <th>Symbol</th>
                <th>Type</th>
                <th>Metrics</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {models.map((m) => (
                <tr key={m.model_id}>
                  <td>{m.model_id}</td>
                  <td>{m.symbol}</td>
                  <td>{m.model_type} ({m.task_type})</td>
                  <td><code>{JSON.stringify(m.metrics)}</code></td>
                  <td>
                    <button type="button" className="btn btn-secondary" onClick={() => handlePredict(m.model_id, m.symbol)}>
                      Predict
                    </button>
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
