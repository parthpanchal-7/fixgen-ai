import React from 'react';
import { ScanLine, ShieldAlert, Database } from 'lucide-react';

export default function HomePage({ onStart }) {
  return (
    <div className="stack" style={{ gap: '1.5rem' }}>
      <section className="card stack hero-card">
        <span className="pill" style={{ width: 'fit-content' }}>IND02 • Industry 4.0 &amp; Manufacturing</span>
        <h1 className="hero-title">
          Contextualized Field Repair Intelligence for Multi-Generational Machinery
        </h1>
        <p className="muted" style={{ maxWidth: '680px', fontSize: '1rem' }}>
          Snap a photo of any Pillar Drill, Mill-Drill, or Drill Press. FixGen AI detects the
          generation, cites the exact manual page, flags cross-generation conflicts, and safely
          handles local/unlisted manufacturers.
        </p>
        <div>
          <button className="btn btn-primary" onClick={onStart}>
            <ScanLine size={16} />
            Start Scanning &amp; Diagnosing
          </button>
        </div>
      </section>

      <section className="grid-3">
        <div className="card stack">
          <ScanLine size={22} color="#38bdf8" />
          <h3>Vision + OCR + CLIP</h3>
          <p className="muted">
            Identifies machine type, generation hardware clues, and nameplate specs before querying
            the manual database.
          </p>
        </div>
        <div className="card stack">
          <ShieldAlert size={22} color="#ef4444" />
          <h3>Dual-Query Conflict Alerts</h3>
          <p className="muted">
            Checks the target generation manual alongside adjacent generations to catch differing
            voltages, fuses, and RPM limits.
          </p>
        </div>
        <div className="card stack">
          <Database size={22} color="#f59e0b" />
          <h3>Local OEM Fallback</h3>
          <p className="muted">
            Detects unlisted regional machines, collects motor plate/bill/manual evidence, and falls
            back cleanly with a 3-tier trust badge.
          </p>
        </div>
      </section>
    </div>
  );
}
