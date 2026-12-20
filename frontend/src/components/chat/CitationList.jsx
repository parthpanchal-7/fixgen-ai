import React from 'react';
import { FileText } from 'lucide-react';

export default function CitationList({ citations = [] }) {
  if (!citations || citations.length === 0) return null;

  return (
    <div className="stack" style={{ gap: '0.45rem' }}>
      <span className="label" style={{ marginBottom: 0 }}>Sources &amp; Page Citations</span>
      <div className="row" style={{ alignItems: 'flex-start', maxWidth: '100%' }}>
        {citations.map((c, idx) => (
          <details key={idx} className="citation-item">
            <summary className="pill citation-summary">
              <FileText size={13} />
              <span>
                {c.source || c.filename} {c.page != null ? `• p.${c.page}` : ''}
              </span>
            </summary>
            <div className="citation-excerpt">
              {c.excerpt || 'No excerpt available for this citation.'}
            </div>
          </details>
        ))}
      </div>
    </div>
  );
}
