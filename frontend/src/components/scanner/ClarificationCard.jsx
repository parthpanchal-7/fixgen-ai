import React from 'react';
import { HelpCircle } from 'lucide-react';

export default function ClarificationCard({ data, onPick, loading }) {
  return (
    <div className="card stack">
      <div className="row">
        <HelpCircle size={18} color="#38bdf8" />
        <h3>Quick Verification Needed</h3>
      </div>
      <p className="muted">
        Detected <strong>{data.detected}</strong> (confidence: {data.confidence}%). {data.question}
      </p>
      <div className="row clarify-options">
        {(data.options || []).map((opt) => (
          <button
            key={opt.value}
            className="btn btn-secondary"
            disabled={loading}
            onClick={() => onPick(opt.value)}
          >
            {opt.label}
          </button>
        ))}
      </div>
    </div>
  );
}
