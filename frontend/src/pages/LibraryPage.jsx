import React, { useEffect, useState } from 'react';
import { Plus, FileText, Clock } from 'lucide-react';
import { fetchManuals, fetchPendingLocalMachines } from '../api/client';
import ManualUploadModal from '../components/manuals/ManualUploadModal';

export default function LibraryPage() {
  const [manuals, setManuals] = useState([]);
  const [pending, setPending] = useState([]);
  const [showModal, setShowModal] = useState(false);

  async function load() {
    try {
      const [m, p] = await Promise.all([fetchManuals(), fetchPendingLocalMachines()]);
      setManuals(m.manuals || []);
      setPending(p.submissions || []);
    } catch {
      // Backend might not be running yet
    }
  }

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="stack" style={{ gap: '1.25rem' }}>
      <div className="row library-header" style={{ justifyContent: 'space-between' }}>
        <h2>Indexed Manual Library</h2>
        <button className="btn btn-primary" onClick={() => setShowModal(true)}>
          <Plus size={16} />
          Upload OEM Manual
        </button>
      </div>

      <div className="card stack">
        {manuals.length === 0 ? (
          <p className="muted">
            No manuals indexed yet. Run <code>scripts/ingest_manuals.py</code> or upload a PDF above.
          </p>
        ) : (
          manuals.map((m) => (
            <div key={m.id} className="library-row">
              <div className="library-row-main">
                <FileText size={16} color="#38bdf8" style={{ flexShrink: 0 }} />
                <div className="library-row-text">
                  <strong>{m.brand} {m.model}</strong>
                  <div className="muted">{m.filename} • {m.machine_type} ({m.generation})</div>
                </div>
              </div>
              <span className="pill" style={{ flexShrink: 0 }}>{m.chunk_count} chunks</span>
            </div>
          ))
        )}
      </div>

      <div className="card stack">
        <div className="row">
          <Clock size={18} color="#f59e0b" />
          <h3>Pending Local / Unlisted Machine Submissions</h3>
        </div>
        {pending.length === 0 ? (
          <p className="muted">No pending local machine submissions yet.</p>
        ) : (
          pending.map((s) => (
            <div key={s.id} className="library-row">
              <div className="library-row-text">
                <strong>{s.company_name}</strong> {s.model_number ? `(${s.model_number})` : ''}
                <div className="muted">{s.detected_machine_type} • {s.inferred_generation} • {s.purchase_year || 'Year N/A'}</div>
              </div>
              <span className="badge badge-amber" style={{ flexShrink: 0 }}>{s.review_status}</span>
            </div>
          ))
        )}
      </div>

      {showModal && <ManualUploadModal onClose={() => setShowModal(false)} onUploaded={load} />}
    </div>
  );
}
