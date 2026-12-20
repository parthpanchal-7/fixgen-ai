import React from 'react';
import { AlertOctagon } from 'lucide-react';

export default function ConflictAlert({ warnings = [] }) {
  if (!warnings || warnings.length === 0) return null;

  return (
    <div className="alert stack" style={{ gap: '0.45rem' }}>
      <div className="row" style={{ gap: '0.45rem', fontWeight: 700 }}>
        <AlertOctagon size={16} />
        <span>Cross-Generation Safety Warning</span>
      </div>
      <ul style={{ paddingLeft: '1.25rem' }}>
        {warnings.map((w, idx) => (
          <li key={idx} style={{ marginBottom: '0.2rem' }}>
            {w}
          </li>
        ))}
      </ul>
    </div>
  );
}
