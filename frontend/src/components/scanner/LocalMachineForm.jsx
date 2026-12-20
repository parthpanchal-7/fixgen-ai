import React, { useState } from 'react';
import { AlertTriangle, Send, SkipForward } from 'lucide-react';
import { resizeImage } from '../../utils/imageResize';

export default function LocalMachineForm({ data, onSubmit, loading }) {
  const [companyName, setCompanyName] = useState(
    data.preliminary_detection?.detected_brand || ''
  );
  const [modelNumber, setModelNumber] = useState('');
  const [purchaseYear, setPurchaseYear] = useState('');
  const [extraPhotos, setExtraPhotos] = useState([]);
  const [billFile, setBillFile] = useState(null);
  const [manualFile, setManualFile] = useState(null);

  async function handleExtraPhotos(e) {
    const list = Array.from(e.target.files || []);
    const resized = await Promise.all(list.map((f) => resizeImage(f, 1024, 0.85)));
    setExtraPhotos(resized);
  }

  function handleFormSubmit(e) {
    e.preventDefault();
    onSubmit({
      companyName: companyName.trim() || 'Unbranded / Local',
      modelNumber: modelNumber.trim() || null,
      purchaseYear: purchaseYear ? Number(purchaseYear) : null,
      extraPhotos,
      billFile,
      manualFile,
    });
  }

  function handleSkip() {
    onSubmit({
      companyName: companyName.trim() || 'Unbranded / Local',
      modelNumber: null,
      purchaseYear: null,
      extraPhotos: [],
      billFile: null,
      manualFile: null,
    });
  }

  const prelim = data.preliminary_detection || {};

  return (
    <form className="card stack" onSubmit={handleFormSubmit}>
      <div className="alert-amber alert row" style={{ alignItems: 'flex-start' }}>
        <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
        <div>
          <strong>Local / Unlisted Manufacturer Detected</strong>
          <p style={{ marginTop: '0.25rem' }}>{data.message}</p>
          {prelim.machine_type && (
            <p style={{ marginTop: '0.35rem', opacity: 0.9 }}>
              Preliminary read: <strong>{prelim.machine_type}</strong> | Est. generation:{' '}
              <strong>{prelim.visual_generation_guess || 'uncertain'}</strong>
              {prelim.closest_architecture ? ` | Looks like: ${prelim.closest_architecture}` : ''}
            </p>
          )}
        </div>
      </div>

      <div className="grid-3">
        <div>
          <label className="label">Company / Manufacturer Name</label>
          <input
            className="input"
            placeholder="e.g. Local Rajkot / Unbranded"
            value={companyName}
            onChange={(e) => setCompanyName(e.target.value)}
          />
        </div>
        <div>
          <label className="label">Model or Serial Number (optional)</label>
          <input
            className="input"
            placeholder="e.g. PD-25"
            value={modelNumber}
            onChange={(e) => setModelNumber(e.target.value)}
          />
        </div>
        <div>
          <label className="label">Approx. Purchase Year (optional)</label>
          <input
            className="input"
            type="number"
            min="1950"
            max="2030"
            placeholder="e.g. 2018"
            value={purchaseYear}
            onChange={(e) => setPurchaseYear(e.target.value)}
          />
        </div>
      </div>

      <div className="grid-3">
        <div>
          <label className="label">Extra Photos (Nameplate, Motor Plate, Panel)</label>
          <input
            className="input"
            type="file"
            accept="image/*"
            multiple
            onChange={handleExtraPhotos}
          />
          {extraPhotos.length > 0 && (
            <span className="muted">{extraPhotos.length} photo(s) ready</span>
          )}
        </div>
        <div>
          <label className="label">Purchase Bill / Invoice (optional)</label>
          <input
            className="input"
            type="file"
            accept="image/*,.pdf"
            onChange={(e) => setBillFile(e.target.files?.[0] || null)}
          />
        </div>
        <div>
          <label className="label">User Manual / Wiring Diagram (optional)</label>
          <input
            className="input"
            type="file"
            accept="image/*,.pdf"
            onChange={(e) => setManualFile(e.target.files?.[0] || null)}
          />
        </div>
      </div>

      <div className="row form-actions-mobile" style={{ justifyContent: 'space-between' }}>
        <button type="button" className="btn btn-secondary" disabled={loading} onClick={handleSkip}>
          <SkipForward size={15} />
          Skip &amp; Use Generic Guide
        </button>
        <button type="submit" className="btn btn-primary" disabled={loading}>
          <Send size={15} />
          {loading ? 'Analyzing Evidence...' : 'Identify & Troubleshoot'}
        </button>
      </div>
    </form>
  );
}
