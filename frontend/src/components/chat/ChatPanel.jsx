import React, { useEffect, useRef } from 'react';
import { BookOpen, Cpu, ShieldAlert, Wrench } from 'lucide-react';
import TrustBadge from '../common/TrustBadge';
import ConflictAlert from '../common/ConflictAlert';
import CitationList from './CitationList';

const QUICK_ACTIONS = [
  {
    label: 'Summarize specs from sources',
    prompt: 'Summarize the key machine specs, power ratings, and generation details from my sources.',
    Icon: BookOpen,
  },
  {
    label: 'Voltage, fuse & safety check',
    prompt: 'What are the exact voltage, motor rating, fuse, and electrical safety precautions?',
    Icon: ShieldAlert,
  },
  {
    label: 'Step-by-step troubleshooting',
    prompt: 'Give me step-by-step troubleshooting checks for this machine.',
    Icon: Wrench,
  },
  {
    label: 'Compare across generations',
    prompt: 'Compare this generation against other generations and highlight any safety or spec differences.',
    Icon: Cpu,
  },
];

export default function ChatPanel({ messages = [], loading = false, onQuickPrompt }) {
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  if (messages.length === 0 && !loading) {
    return (
      <div className="chat-scroll notebook-empty">
        <div className="stack" style={{ gap: '0.4rem', textAlign: 'center', maxWidth: '480px', margin: '0 auto' }}>
          <h3>FixGen Notebook &amp; Lens</h3>
          <p className="muted">
            Add machine photos, bills, or PDF manuals on the left (or select an OEM model), then ask a question below or pick a quick action.
          </p>
        </div>
        <div className="quick-actions">
          {QUICK_ACTIONS.map(({ label, prompt, Icon }) => (
            <button
              key={label}
              type="button"
              className="quick-action-card"
              onClick={() => onQuickPrompt?.(prompt)}
            >
              <Icon size={16} color="#38bdf8" />
              <span>{label}</span>
            </button>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="chat-scroll">
      {messages.map((msg, idx) => {
        if (msg.role === 'user') {
          return (
            <div key={idx} className="msg-user">
              <div className="answer-body">{msg.text}</div>
            </div>
          );
        }

        const profile = msg.identification || msg.machine_profile || {};
        return (
          <div key={idx} className="msg-ai stack">
            <div className="row" style={{ justifyContent: 'space-between' }}>
              <span className="muted" style={{ fontSize: '0.8rem' }}>
                {profile.detected_brand || profile.confirmed_company || 'Unknown OEM'}{' '}
                {profile.detected_model || profile.confirmed_model || ''} •{' '}
                {profile.machine_type || 'Machinery'} (
                {profile.visual_generation_guess || profile.inferred_generation || 'gen?'})
              </span>
              <TrustBadge tier={msg.trust_tier || 'verified_oem_manual'} />
            </div>

            {msg.disclaimer && (
              <div className="alert alert-amber">{msg.disclaimer}</div>
            )}

            <ConflictAlert warnings={msg.cross_gen_warnings} />

            <div className="answer-body">{msg.text}</div>

            <CitationList citations={msg.citations} />

            {msg.saved_for_review && (
              <span className="muted" style={{ fontSize: '0.8rem' }}>
                Saved to pending review queue to expand the FixGen AI database.
              </span>
            )}
          </div>
        );
      })}

      {loading && (
        <div className="msg-ai">
          <span className="muted">Analyzing sources &amp; retrieving manual passages...</span>
        </div>
      )}
      <div ref={endRef} />
    </div>
  );
}
