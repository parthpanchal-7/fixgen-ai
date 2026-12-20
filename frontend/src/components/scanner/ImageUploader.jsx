import React, { useRef, useState } from 'react';
import { Camera, FilePlus2, FileText, Image as ImageIcon, X } from 'lucide-react';
import { resizeImage } from '../../utils/imageResize';

export function detectFileRole(file) {
  const name = (file?.name || '').toLowerCase();
  const isImage = file?.type?.startsWith('image/') || /\.(png|jpe?g|webp|gif|bmp)$/i.test(name);
  if (isImage) return 'photo';
  if (/bill|invoice|receipt/.test(name)) return 'bill';
  return 'manual';
}

export async function prepareNotebookFiles(fileList) {
  const rawFiles = Array.from(fileList || []);
  const prepared = await Promise.all(
    rawFiles.map(async (raw) => {
      const isImage = raw.type?.startsWith('image/');
      const file = isImage ? await resizeImage(raw, 1024, 0.85) : raw;
      return {
        id: `${file.name}-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        file,
        name: file.name,
        role: detectFileRole(file),
        active: true,
        status: 'new',
        chunks: 0,
        previewUrl: isImage ? URL.createObjectURL(file) : null,
      };
    })
  );
  return prepared;
}

export default function ImageUploader({
  sources = [],
  onAddFiles,
  onToggleSource,
  onChangeRole,
  onRemoveSource,
}) {
  const cameraRef = useRef(null);
  const filesRef = useRef(null);
  const [dragging, setDragging] = useState(false);

  function handlePick(e) {
    if (e.target.files?.length) {
      onAddFiles?.(e.target.files);
      e.target.value = '';
    }
  }

  function handleDrop(e) {
    e.preventDefault();
    setDragging(false);
    if (e.dataTransfer?.files?.length) {
      onAddFiles?.(e.dataTransfer.files);
    }
  }

  return (
    <div className="stack" style={{ gap: '0.75rem' }}>
      <div
        className={`dropzone ${dragging ? 'dragging' : ''}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >
        <input
          ref={cameraRef}
          type="file"
          accept="image/*"
          capture="environment"
          hidden
          onChange={handlePick}
        />
        <input
          ref={filesRef}
          type="file"
          accept="image/*,.pdf"
          multiple
          hidden
          onChange={handlePick}
        />

        <div className="stack" style={{ alignItems: 'center', gap: '0.55rem' }}>
          <strong style={{ fontSize: '0.9rem' }}>Drop machine photos, bills, or PDF manuals</strong>
          <span className="muted" style={{ fontSize: '0.78rem' }}>
            Nameplates, motor plates, purchase invoices, or full OEM manuals.
          </span>
          <div className="uploader-actions">
            <button
              type="button"
              className="btn btn-secondary"
              style={{ padding: '0.45rem 0.8rem', fontSize: '0.82rem' }}
              onClick={() => cameraRef.current?.click()}
            >
              <Camera size={15} color="#38bdf8" />
              Lens (Camera)
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              style={{ padding: '0.45rem 0.8rem', fontSize: '0.82rem' }}
              onClick={() => filesRef.current?.click()}
            >
              <FilePlus2 size={15} color="#38bdf8" />
              Add PDF / Photo
            </button>
          </div>
        </div>
      </div>

      {sources.length > 0 && (
        <div className="stack" style={{ gap: '0.45rem' }}>
          {sources.map((src) => (
            <div key={src.id} className="source-item">
              <div className="source-main">
                <input
                  type="checkbox"
                  checked={src.active}
                  onChange={() => onToggleSource?.(src.id)}
                  title="Include in Q&A context"
                />
                {src.previewUrl ? (
                  <img src={src.previewUrl} alt={src.name} className="source-thumb" />
                ) : src.role === 'photo' ? (
                  <ImageIcon size={16} color="#38bdf8" style={{ flexShrink: 0 }} />
                ) : (
                  <FileText size={16} color="#38bdf8" style={{ flexShrink: 0 }} />
                )}
                <div className="source-meta">
                  <span className="source-name" title={src.name}>
                    {src.name}
                  </span>
                  <span className="source-status">
                    {src.status === 'indexed'
                      ? src.chunks > 0
                        ? `Indexed • ${src.chunks} chunks`
                        : 'Indexed'
                      : 'New'}
                  </span>
                </div>
              </div>
              <div className="source-controls">
                <select
                  className="select source-role"
                  value={src.role}
                  onChange={(e) => onChangeRole?.(src.id, e.target.value)}
                  aria-label={`Role for ${src.name}`}
                >
                  <option value="photo">Photo</option>
                  <option value="manual">Manual</option>
                  <option value="bill">Bill</option>
                </select>
                <button
                  type="button"
                  className="source-remove"
                  onClick={() => onRemoveSource?.(src.id)}
                  title="Remove source"
                  aria-label={`Remove ${src.name}`}
                >
                  <X size={14} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
