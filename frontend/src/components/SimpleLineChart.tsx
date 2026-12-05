import React from 'react';

interface Point {
  label: string;
  value: number;
}

export function SimpleLineChart({
  data,
  title,
  color = '#3b82f6',
  height = 220,
}: {
  data: Point[];
  title?: string;
  color?: string;
  height?: number;
}) {
  if (!data || data.length < 2) {
    return (
      <div className="muted" style={{ padding: '24px 0', textAlign: 'center' }}>
        Not enough data points to render chart.
      </div>
    );
  }

  const width = 720;
  const pad = 28;
  const values = data.map((d) => d.value);
  const minVal = Math.min(...values);
  const maxVal = Math.max(...values);
  const span = maxVal - minVal || 1;

  const coords = data.map((d, i) => {
    const x = pad + (i / (data.length - 1)) * (width - pad * 2);
    const y = height - pad - ((d.value - minVal) / span) * (height - pad * 2);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });

  return (
    <div>
      {title && <div className="card-title">{title}</div>}
      <svg viewBox={`0 0 ${width} ${height}`} style={{ width: '100%', height: `${height}px` }}>
        <line x1={pad} y1={pad} x2={pad} y2={height - pad} stroke="#263147" strokeWidth="1" />
        <line x1={pad} y1={height - pad} x2={width - pad} y2={height - pad} stroke="#263147" strokeWidth="1" />
        <polyline fill="none" stroke={color} strokeWidth="2.2" points={coords.join(' ')} />
        <text x={pad} y={16} fill="#93a4bd" fontSize="11">
          Max: {maxVal.toFixed(2)}
        </text>
        <text x={pad} y={height - 8} fill="#93a4bd" fontSize="11">
          Min: {minVal.toFixed(2)} ({data[0].label.slice(0, 10)} → {data[data.length - 1].label.slice(0, 10)})
        </text>
      </svg>
    </div>
  );
}
