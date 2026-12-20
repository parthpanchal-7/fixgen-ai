import React, { useState } from 'react';
import { X, Upload } from 'lucide-react';
import { uploadManual } from '../../api/client';

export default function ManualUploadModal({ onClose, onUploaded }) {
  const [file, setFile] = useState(null);
  const [brand, setBrand] = useState('');
  const [model, setModel] = useState('');
  const [machineType, setMachineType] = useState('pillar_drill');
  const [generation, setGeneration] = useState('gen1');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function handleSubmit(e) {
    e.preventDefault();
    if (!file || !brand.trim()) {
      setError('Please select a PDF file and enter the brand name.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      await uploadManual({ file, brand: brand.trim(), model: model.trim(), machineType, generation });
      onUploaded();
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="modal-backdrop">
      <form className="card modal stack" onSubmit={handleSubmit}>
        <div className="row" style={{ justifyContent: 'space-between' }}>
          <h3>Upload OEM Manual (PDF)</h3>
          <button type="button" className="nav-btn" onClick={onClose}>
            <X size={18} />
          </button>
        </div>

        {error && <div className="alert">{error}</div>}

        <div>
          <label className="label">PDF File</label>
          <input className="input" type="file" accept=".pdf" onChange={(e) => setFile(e.target.files?.[0] || null)} />
        </div>
        <div className="grid-2">
          <div>
            <label className="label">Brand / OEM</label>
            <input className="input" placeholder="e.g. Flott" value={brand} onChange={(e) => setBrand(e.target.value)} />
          </div>
          <div>
            <label className="label">Model</label>
            <input className="input" placeholder="e.g. SB 18 Plus" value={model} onChange={(e) => setModel(e.target.value)} />
          </div>
        </div>
        <div className="grid-2">
          <div>
            <label className="label">Machine Type</label>
            <select className="select" value={machineType} onChange={(e) => setMachineType(e.target.value)}>
              <option value="pillar_drill">Pillar Drill</option>
              <option value="mill_drill">Mill-Drill</option>
              <option value="drill_press">Drill Press</option>
            </select>
          </div>
          <div>
            <label className="label">Generation</label>
            <select className="select" value={generation} onChange={(e) => setGeneration(e.target.value)}>
              <option value="gen1">Gen 1 (Belt / Manual)</option>
              <option value="gen2">Gen 2 (Geared / DRO)</option>
              <option value="gen3">Gen 3 (Digital / CNC)</option>
            </select>
          </div>
        </div>

        <button type="submit" className="btn btn-primary" disabled={loading}>
          <Upload size={15} />
          {loading ? 'Indexing PDF...' : 'Upload & Index'}
        </button>
      </form>
    </div>
  );
}
