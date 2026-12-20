import React, { useEffect, useMemo, useRef, useState } from 'react';
import { CheckCircle2, Paperclip, RotateCcw, Send, X } from 'lucide-react';
import ImageUploader, { prepareNotebookFiles } from '../components/scanner/ImageUploader';
import ClarificationCard from '../components/scanner/ClarificationCard';
import LocalMachineForm from '../components/scanner/LocalMachineForm';
import ChatPanel from '../components/chat/ChatPanel';
import {
  identifyAndDiagnose,
  clarifyGeneration,
  submitLocalMachine,
  fetchManuals,
} from '../api/client';

const STEPS = [
  { full: '1. Add Sources', short: '1. Sources' },
  { full: '2. Confirm Gen', short: '2. Confirm' },
  { full: '3. Troubleshoot', short: '3. Fix' },
];

const DEFAULT_SYMPTOM_CHIPS = [
  'Spindle vibration',
  "Motor won't start / trips",
  'Change belt / RPM',
  'Overheating',
  'Fuse & wiring specs',
];

const OTHER_MODEL_VALUE = '__other__';

const DEFAULT_MACHINE_TYPES = ['pillar_drill', 'mill_drill', 'drill_press'];

const GENERATION_OPTIONS = [
  { value: 'gen1', label: 'Gen 1 (Belt / Manual)' },
  { value: 'gen2', label: 'Gen 2 (Geared / Variable Digital)' },
  { value: 'gen3', label: 'Gen 3 (Smart / DVR / CNC)' },
];

function formatMachineType(type) {
  return (type || '').replace(/_/g, ' ').replace(/\b\w/g, (ch) => ch.toUpperCase());
}

function toMachineTypeSlug(type) {
  return (type || '').trim().toLowerCase().replace(/\s+/g, '_');
}

export default function DiagnosePage() {
  const attachInputRef = useRef(null);
  const abortRef = useRef(null);
  const sourcesRef = useRef([]);

  const [mode, setMode] = useState('photo');
  const [mobileTab, setMobileTab] = useState('sources');
  const [sources, setSources] = useState([]);
  const [useOemLibrary, setUseOemLibrary] = useState(true);

  const [sessionId, setSessionId] = useState(null);
  const [activeMachine, setActiveMachine] = useState(null);
  const [pendingGate, setPendingGate] = useState(null);
  const [pendingQuestion, setPendingQuestion] = useState('');

  const [messages, setMessages] = useState([]);
  const [suggestedQuestions, setSuggestedQuestions] = useState([]);
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const [manuals, setManuals] = useState([]);
  const [manualsLoading, setManualsLoading] = useState(false);
  const [selectedType, setSelectedType] = useState('pillar_drill');
  const [selectedManualId, setSelectedManualId] = useState('');
  const [customBrand, setCustomBrand] = useState('');
  const [customModel, setCustomModel] = useState('');
  const [selectedGen, setSelectedGen] = useState('gen1');

  useEffect(() => {
    sourcesRef.current = sources;
  }, [sources]);

  useEffect(() => {
    return () => {
      abortRef.current?.abort();
      sourcesRef.current.forEach((s) => {
        if (s.previewUrl) URL.revokeObjectURL(s.previewUrl);
      });
    };
  }, []);

  function cancelActiveRequest() {
    if (abortRef.current) {
      abortRef.current.abort();
      abortRef.current = null;
    }
    setLoading(false);
  }

  function startAbortController() {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    return controller;
  }

  useEffect(() => {
    if (mode !== 'select' || manuals.length > 0) return;
    let cancelled = false;
    setManualsLoading(true);
    fetchManuals()
      .then((data) => {
        if (cancelled) return;
        const list = data.manuals || [];
        setManuals(list);
        if (list.length > 0) {
          const first = list[0];
          setSelectedType(first.machine_type);
          setSelectedManualId(first.id);
          setSelectedGen((first.generation || 'gen1').toLowerCase());
        } else {
          setSelectedManualId(OTHER_MODEL_VALUE);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setSelectedManualId(OTHER_MODEL_VALUE);
          setError(err.message);
        }
      })
      .finally(() => {
        if (!cancelled) setManualsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [mode, manuals.length]);

  const machineTypes = useMemo(
    () => [...new Set([...DEFAULT_MACHINE_TYPES, ...manuals.map((m) => m.machine_type)])],
    [manuals]
  );

  const modelsForType = useMemo(
    () => manuals.filter((m) => m.machine_type === selectedType),
    [manuals, selectedType]
  );

  const isOtherModel = selectedManualId === OTHER_MODEL_VALUE;

  const selectedManual = useMemo(
    () => (isOtherModel ? null : manuals.find((m) => m.id === selectedManualId) || null),
    [manuals, selectedManualId, isOtherModel]
  );

  const hasAssistantReply = useMemo(
    () => messages.some((m) => m.role === 'assistant'),
    [messages]
  );

  const activeStep = useMemo(() => {
    if (hasAssistantReply) return 3;
    if (pendingGate || activeMachine) return 2;
    return 1;
  }, [hasAssistantReply, pendingGate, activeMachine]);

  const chipsToShow =
    hasAssistantReply && suggestedQuestions.length > 0
      ? suggestedQuestions
      : DEFAULT_SYMPTOM_CHIPS;

  function handleTypeChange(nextType) {
    setSelectedType(nextType);
    const matches = manuals.filter((m) => m.machine_type === nextType);
    if (matches.length > 0) {
      const first = matches[0];
      const nextGen = (first.generation || 'gen1').toLowerCase();
      setSelectedManualId(first.id);
      setSelectedGen(nextGen);
      if (activeMachine) {
        setActiveMachine({
          detected_brand: first.brand,
          detected_model: first.model || first.filename,
          machine_type: first.machine_type,
          visual_generation_guess: nextGen,
          confidence: 100,
        });
      }
    } else {
      setSelectedManualId(OTHER_MODEL_VALUE);
      if (activeMachine) {
        setActiveMachine({
          detected_brand: customBrand.trim() || 'Other / Unlisted',
          detected_model: customModel.trim() || null,
          machine_type: nextType,
          visual_generation_guess: selectedGen,
          confidence: 100,
        });
      }
    }
  }

  function handleModelChange(nextId) {
    setSelectedManualId(nextId);
    if (nextId === OTHER_MODEL_VALUE) {
      if (activeMachine) {
        setActiveMachine({
          detected_brand: customBrand.trim() || 'Other / Unlisted',
          detected_model: customModel.trim() || null,
          machine_type: toMachineTypeSlug(selectedType || 'pillar_drill'),
          visual_generation_guess: selectedGen,
          confidence: 100,
        });
      }
      return;
    }
    const match = manuals.find((m) => m.id === nextId);
    if (match) {
      const nextGen = (match.generation || 'gen1').toLowerCase();
      setSelectedGen(nextGen);
      if (activeMachine) {
        setActiveMachine({
          detected_brand: match.brand,
          detected_model: match.model || match.filename,
          machine_type: match.machine_type || selectedType,
          visual_generation_guess: nextGen,
          confidence: 100,
        });
      }
    }
  }

  function handleCustomBrandChange(val) {
    setCustomBrand(val);
    if (activeMachine && mode === 'select' && isOtherModel) {
      setActiveMachine((prev) => ({
        ...(prev || {}),
        detected_brand: val.trim() || 'Other / Unlisted',
      }));
    }
  }

  function handleCustomModelChange(val) {
    setCustomModel(val);
    if (activeMachine && mode === 'select' && isOtherModel) {
      setActiveMachine((prev) => ({
        ...(prev || {}),
        detected_model: val.trim() || null,
      }));
    }
  }

  function handleGenChange(nextGen) {
    setSelectedGen(nextGen);
    if (activeMachine && mode === 'select') {
      setActiveMachine((prev) => ({
        ...(prev || {}),
        visual_generation_guess: nextGen,
      }));
    }
  }

  function handleSetActiveModel() {
    if (!selectedManual && !isOtherModel) {
      setError('Select an indexed manual or choose Other first.');
      return;
    }
    setError('');
    setPendingGate(null);
    if (isOtherModel) {
      setActiveMachine({
        detected_brand: customBrand.trim() || 'Other / Unlisted',
        detected_model: customModel.trim() || null,
        machine_type: toMachineTypeSlug(selectedType || 'pillar_drill'),
        visual_generation_guess: selectedGen,
        confidence: 100,
      });
    } else {
      setActiveMachine({
        detected_brand: selectedManual.brand,
        detected_model: selectedManual.model || selectedManual.filename,
        machine_type: toMachineTypeSlug(selectedManual.machine_type || selectedType),
        visual_generation_guess: selectedGen,
        confidence: 100,
      });
    }
    setMobileTab('chat');
  }

  async function handleAddFiles(fileList) {
    const prepared = await prepareNotebookFiles(fileList);
    if (prepared.length === 0) return;
    setSources((prev) => {
      const byName = new Map(prev.map((item) => [item.name, item]));
      prepared.forEach((item) => {
        const existing = byName.get(item.name);
        if (existing?.previewUrl) {
          URL.revokeObjectURL(existing.previewUrl);
        }
        byName.set(item.name, item);
      });
      return Array.from(byName.values());
    });
    setError('');
  }

  function handleToggleSource(id) {
    setSources((prev) =>
      prev.map((s) => (s.id === id ? { ...s, active: !s.active } : s))
    );
  }

  function handleChangeRole(id, role) {
    setSources((prev) =>
      prev.map((s) => (s.id === id ? { ...s, role } : s))
    );
  }

  function handleRemoveSource(id) {
    setSources((prev) => {
      const target = prev.find((s) => s.id === id);
      if (target?.previewUrl) {
        URL.revokeObjectURL(target.previewUrl);
      }
      return prev.filter((s) => s.id !== id);
    });
  }

  function handleResetNotebook() {
    abortRef.current?.abort();
    abortRef.current = null;
    sourcesRef.current.forEach((s) => {
      if (s.previewUrl) URL.revokeObjectURL(s.previewUrl);
    });
    setLoading(false);
    setSessionId(null);
    setSources([]);
    setActiveMachine(null);
    setPendingGate(null);
    setPendingQuestion('');
    setMessages([]);
    setSuggestedQuestions([]);
    setQuestion('');
    setCustomBrand('');
    setCustomModel('');
    setError('');
  }

  function syncSourcesFromResponse(serverSources = [], uploadedNames = new Set()) {
    const serverByName = new Map((serverSources || []).map((s) => [s.name, s]));
    setSources((prev) =>
      prev.map((item) => {
        const srv = serverByName.get(item.name);
        if (srv) {
          return {
            ...item,
            status: 'indexed',
            role: srv.role || item.role,
            chunks: srv.chunks ?? item.chunks,
          };
        }
        if (uploadedNames.has(item.name)) {
          return { ...item, status: 'indexed' };
        }
        return item;
      })
    );
  }

  function appendAssistantTurn(data) {
    const profile = data.identification || data.machine_profile || activeMachine;
    if (profile) {
      setActiveMachine((prev) => ({
        ...(prev || {}),
        ...profile,
        confidence: data.confidence ?? profile.confidence ?? prev?.confidence,
      }));
    }
    setMessages((prev) => [
      ...prev,
      {
        role: 'assistant',
        text: data.answer || '',
        trust_tier: data.trust_tier,
        disclaimer: data.disclaimer,
        cross_gen_warnings: data.cross_gen_warnings || [],
        citations: data.citations || [],
        identification: profile,
        saved_for_review: data.saved_for_review,
      },
    ]);
    if (Array.isArray(data.suggested_questions) && data.suggested_questions.length > 0) {
      setSuggestedQuestions(data.suggested_questions);
    }
  }

  async function sendPrompt(promptOverride) {
    const text = (promptOverride !== undefined ? promptOverride : question).trim();
    if (!text) {
      setError('Enter a troubleshooting question or pick a suggestion chip.');
      return;
    }

    const newSources = sources.filter((s) => s.status === 'new');
    const hasSelectModel = mode === 'select' && (Boolean(selectedManual) || isOtherModel);
    if (newSources.length === 0 && !activeMachine && !sessionId && !hasSelectModel) {
      setError('Add at least one photo/PDF source or select an OEM model on the left first.');
      return;
    }

    setError('');
    setMobileTab('chat');
    const priorHistory = messages.slice(-6).map((m) => ({ role: m.role, text: m.text }));
    setMessages((prev) => [...prev, { role: 'user', text }]);
    if (promptOverride === undefined) {
      setQuestion('');
    }
    const controller = startAbortController();
    setLoading(true);

    const activeSourceNames = sources.filter((s) => s.active).map((s) => s.name);

    try {
      if (newSources.length > 0) {
        const fileRoles = {};
        newSources.forEach((s) => {
          fileRoles[s.name] = s.role;
        });
        const uploadedNames = new Set(newSources.map((s) => s.name));

        const data = await identifyAndDiagnose({
          files: newSources.map((s) => s.file),
          question: text,
          sessionId,
          useOemLibrary,
          activeSources: sources.length > 0 ? activeSourceNames : null,
          fileRoles,
          signal: controller.signal,
        });

        if (data.session_id) setSessionId(data.session_id);
        syncSourcesFromResponse(data.sources, uploadedNames);

        if (data.status === 'needs_clarification' || data.status === 'unknown_manufacturer') {
          if (data.identification || data.preliminary_detection) {
            setActiveMachine(data.identification || data.preliminary_detection);
          }
          setPendingQuestion(text);
          setPendingGate(data);
        } else {
          setPendingGate(null);
          appendAssistantTurn(data);
        }
      } else {
        const machine = activeMachine || {};
        const rawMachineType = hasSelectModel
          ? (selectedManual?.machine_type || selectedType || 'pillar_drill')
          : machine.machine_type || selectedType || 'pillar_drill';
        const targetGen = hasSelectModel
          ? selectedGen
          : machine.visual_generation_guess || machine.inferred_generation || selectedGen || 'gen1';
        const targetBrand = hasSelectModel
          ? (isOtherModel ? (customBrand.trim() || 'Other / Unlisted') : selectedManual.brand)
          : machine.detected_brand || machine.confirmed_company || null;
        const targetModel = hasSelectModel
          ? (isOtherModel ? (customModel.trim() || null) : (selectedManual.model || selectedManual.filename))
          : machine.detected_model || machine.confirmed_model || null;

        if (hasSelectModel && !activeMachine) {
          setActiveMachine({
            detected_brand: targetBrand,
            detected_model: targetModel,
            machine_type: toMachineTypeSlug(rawMachineType),
            visual_generation_guess: targetGen,
            confidence: 100,
          });
        }

        const data = await clarifyGeneration({
          sessionId,
          machineType: toMachineTypeSlug(rawMachineType),
          selectedGeneration: targetGen,
          question: text,
          brand: targetBrand,
          model: targetModel,
          useOemLibrary,
          activeSources: sources.length > 0 ? activeSourceNames : null,
          history: priorHistory,
          signal: controller.signal,
        });
        if (data.session_id) setSessionId(data.session_id);
        setPendingGate(null);
        appendAssistantTurn(data);
      }
    } catch (err) {
      if (!err?.isAborted) {
        setError(err.message);
      }
    } finally {
      if (abortRef.current === controller) {
        abortRef.current = null;
        setLoading(false);
      }
    }
  }

  async function handleClarify(selectedGeneration) {
    if (!pendingGate) return;
    const controller = startAbortController();
    setLoading(true);
    setError('');
    const activeSourceNames = sources.filter((s) => s.active).map((s) => s.name);
    try {
      const data = await clarifyGeneration({
        sessionId: pendingGate.session_id || sessionId,
        machineType: pendingGate.detected,
        selectedGeneration,
        question: pendingQuestion || 'Identify this machine and provide troubleshooting steps.',
        brand: activeMachine?.detected_brand || null,
        model: activeMachine?.detected_model || null,
        useOemLibrary,
        activeSources: sources.length > 0 ? activeSourceNames : null,
        history: messages.slice(-6).map((m) => ({ role: m.role, text: m.text })),
        signal: controller.signal,
      });
      if (data.session_id) setSessionId(data.session_id);
      setPendingGate(null);
      appendAssistantTurn(data);
    } catch (err) {
      if (!err?.isAborted) {
        setError(err.message);
      }
    } finally {
      if (abortRef.current === controller) {
        abortRef.current = null;
        setLoading(false);
      }
    }
  }

  async function handleLocalSubmit(payload) {
    if (!pendingGate) return;
    const controller = startAbortController();
    setLoading(true);
    setError('');
    try {
      const data = await submitLocalMachine({
        sessionId: pendingGate.session_id || sessionId,
        question: pendingQuestion || 'Identify this machine and provide troubleshooting steps.',
        ...payload,
        signal: controller.signal,
      });
      if (data.session_id) setSessionId(data.session_id);
      setPendingGate(null);
      appendAssistantTurn(data);
    } catch (err) {
      if (!err?.isAborted) {
        setError(err.message);
      }
    } finally {
      if (abortRef.current === controller) {
        abortRef.current = null;
        setLoading(false);
      }
    }
  }

  function handleComposerKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (!loading) sendPrompt();
    }
  }

  return (
    <div className="stack" style={{ gap: '1.1rem' }}>
      <div className="step-bar" aria-label="Diagnosis progress">
        {STEPS.map((step, idx) => {
          const stepNum = idx + 1;
          const cls =
            stepNum < activeStep
              ? 'step-item done'
              : stepNum === activeStep
                ? 'step-item active'
                : 'step-item';
          return (
            <div key={step.full} className={cls}>
              <span className="step-label-full">{step.full}</span>
              <span className="step-label-short">{step.short}</span>
            </div>
          );
        })}
      </div>

      <div className="mobile-only mobile-tabs" role="tablist" aria-label="Mobile notebook panes">
        <button
          type="button"
          className={`mobile-tab-btn ${mobileTab === 'sources' ? 'active' : ''}`}
          onClick={() => setMobileTab('sources')}
        >
          Sources ({sources.length})
        </button>
        <button
          type="button"
          className={`mobile-tab-btn ${mobileTab === 'chat' ? 'active' : ''}`}
          onClick={() => setMobileTab('chat')}
        >
          Chat
        </button>
      </div>

      <div className="notebook-layout">
        {/* Left Pane: Sources & Lens */}
        <aside className={`card notebook-pane ${mobileTab !== 'sources' ? 'mobile-hidden' : ''}`}>
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <h3>Sources &amp; Lens</h3>
            <div className="mode-toggle" role="tablist" aria-label="Source mode">
              <button
                type="button"
                className={`mode-btn ${mode === 'photo' ? 'active' : ''}`}
                onClick={() => {
                  setMode('photo');
                  setError('');
                }}
              >
                Lens &amp; Files
              </button>
              <button
                type="button"
                className={`mode-btn ${mode === 'select' ? 'active' : ''}`}
                onClick={() => {
                  setMode('select');
                  setError('');
                }}
              >
                Select Model
              </button>
            </div>
          </div>

          {mode === 'photo' ? (
            <>
              <ImageUploader
                sources={sources}
                onAddFiles={handleAddFiles}
                onToggleSource={handleToggleSource}
                onChangeRole={handleChangeRole}
                onRemoveSource={handleRemoveSource}
              />
              <label className="row" style={{ fontSize: '0.82rem', color: 'var(--muted)', cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={useOemLibrary}
                  onChange={(e) => setUseOemLibrary(e.target.checked)}
                />
                Also search indexed OEM library
              </label>
            </>
          ) : (
            <div className="stack">
              {manualsLoading ? (
                <p className="muted">Loading indexed manuals...</p>
              ) : (
                <>
                  {manuals.length === 0 && (
                    <div className="alert alert-amber">
                      No indexed manuals found yet. Choose <strong>Other</strong> below for generic guidance, upload a PDF in the Manuals tab, or switch to Lens &amp; Files.
                    </div>
                  )}
                  <div>
                    <label className="label" htmlFor="select-machine-type">Machine Type</label>
                    <select
                      id="select-machine-type"
                      className="select"
                      value={selectedType}
                      onChange={(e) => handleTypeChange(e.target.value)}
                    >
                      {machineTypes.map((t) => (
                        <option key={t} value={t}>
                          {formatMachineType(t)}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="label" htmlFor="select-brand-model">Brand / Model</label>
                    <select
                      id="select-brand-model"
                      className="select"
                      value={selectedManualId || (modelsForType.length === 0 ? OTHER_MODEL_VALUE : '')}
                      onChange={(e) => handleModelChange(e.target.value)}
                    >
                      {modelsForType.map((m) => (
                        <option key={m.id} value={m.id}>
                          {m.brand} — {m.model || m.filename}
                        </option>
                      ))}
                      <option value={OTHER_MODEL_VALUE}>Other (Unlisted / Custom Brand)</option>
                    </select>
                  </div>

                  {isOtherModel && (
                    <div className="stack" style={{ gap: '0.6rem' }}>
                      <div>
                        <label className="label" htmlFor="custom-brand-input">Brand / Manufacturer (optional)</label>
                        <input
                          id="custom-brand-input"
                          className="input"
                          placeholder="e.g. Local / Unbranded"
                          value={customBrand}
                          onChange={(e) => handleCustomBrandChange(e.target.value)}
                        />
                      </div>
                      <div>
                        <label className="label" htmlFor="custom-model-input">Model Number (optional)</label>
                        <input
                          id="custom-model-input"
                          className="input"
                          placeholder="e.g. PD-25"
                          value={customModel}
                          onChange={(e) => handleCustomModelChange(e.target.value)}
                        />
                      </div>
                    </div>
                  )}

                  <div>
                    <label className="label" htmlFor="select-generation">Generation</label>
                    <select
                      id="select-generation"
                      className="select"
                      value={selectedGen}
                      onChange={(e) => handleGenChange(e.target.value)}
                    >
                      {GENERATION_OPTIONS.map((g) => (
                        <option key={g.value} value={g.value}>
                          {g.label}
                        </option>
                      ))}
                    </select>
                  </div>

                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={handleSetActiveModel}
                  >
                    <CheckCircle2 size={15} color="#38bdf8" />
                    Set Active Model
                  </button>
                </>
              )}
            </div>
          )}

          {activeMachine && (
            <div className="machine-card">
              <div className="row" style={{ justifyContent: 'space-between' }}>
                <strong style={{ fontSize: '0.84rem' }}>Detected Machine</strong>
                <button
                  type="button"
                  className="btn btn-secondary"
                  style={{ padding: '0.25rem 0.55rem', fontSize: '0.74rem' }}
                  onClick={handleResetNotebook}
                >
                  <RotateCcw size={12} />
                  New Notebook
                </button>
              </div>
              <div className="machine-kv">
                <div>
                  <span>Brand</span>
                  {activeMachine.detected_brand || activeMachine.confirmed_company || 'Unknown'}
                </div>
                <div>
                  <span>Model</span>
                  {activeMachine.detected_model || activeMachine.confirmed_model || '—'}
                </div>
                <div>
                  <span>Type</span>
                  {formatMachineType(activeMachine.machine_type || 'unknown')}
                </div>
                <div>
                  <span>Gen</span>
                  {activeMachine.visual_generation_guess || activeMachine.inferred_generation || 'uncertain'}
                </div>
                {(activeMachine.purchase_year || activeMachine.confirmed_year) && (
                  <div>
                    <span>Year</span>
                    {activeMachine.purchase_year || activeMachine.confirmed_year}
                  </div>
                )}
                {activeMachine.confidence != null && (
                  <div>
                    <span>Confidence</span>
                    {activeMachine.confidence}%
                  </div>
                )}
              </div>
            </div>
          )}
        </aside>

        {/* Right Pane: Notebook Chat */}
        <section className={`card notebook-chat-pane ${mobileTab !== 'chat' ? 'mobile-hidden' : ''}`}>
          {activeMachine && (
            <div className="mobile-only mobile-machine-bar">
              <span className="source-name" style={{ flex: 1 }}>
                {activeMachine.detected_brand || activeMachine.confirmed_company || 'Unknown'}{' '}
                {activeMachine.detected_model || activeMachine.confirmed_model || ''} •{' '}
                {activeMachine.visual_generation_guess || activeMachine.inferred_generation || 'gen?'}
              </span>
              <button
                type="button"
                className="btn btn-secondary"
                style={{ minHeight: '32px', padding: '0.2rem 0.55rem', fontSize: '0.75rem' }}
                onClick={handleResetNotebook}
              >
                <RotateCcw size={12} />
                New
              </button>
            </div>
          )}

          <ChatPanel
            messages={messages}
            loading={loading}
            onQuickPrompt={(prompt) => sendPrompt(prompt)}
          />

          {pendingGate?.status === 'needs_clarification' && (
            <ClarificationCard data={pendingGate} onPick={handleClarify} loading={loading} />
          )}

          {pendingGate?.status === 'unknown_manufacturer' && (
            <LocalMachineForm data={pendingGate} onSubmit={handleLocalSubmit} loading={loading} />
          )}

          {error && <div className="alert">{error}</div>}

          <div className="composer">
            <div className="row composer-chips" style={{ gap: '0.4rem' }}>
              {chipsToShow.map((chip) => (
                <button
                  key={chip}
                  type="button"
                  className={`chip ${question === chip ? 'active' : ''}`}
                  onClick={() => setQuestion(chip)}
                >
                  {chip}
                </button>
              ))}
            </div>

            <div className="composer-row">
              <input
                ref={attachInputRef}
                type="file"
                accept="image/*,.pdf"
                multiple
                hidden
                onChange={(e) => {
                  if (e.target.files?.length) {
                    handleAddFiles(e.target.files);
                    e.target.value = '';
                  }
                }}
              />
              <button
                type="button"
                className="icon-btn"
                title="Attach extra PDF or photo"
                aria-label="Attach extra PDF or photo"
                onClick={() => attachInputRef.current?.click()}
              >
                <Paperclip size={17} />
              </button>
              <textarea
                className="textarea"
                rows={2}
                placeholder="Ask a repair question about your sources or machine (Enter to send, Shift+Enter for newline)..."
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={handleComposerKeyDown}
              />
              <button
                type="button"
                className="btn btn-primary composer-send-btn"
                disabled={loading}
                onClick={() => sendPrompt()}
                aria-label="Send message"
              >
                <Send size={15} />
                <span className="send-label">{loading ? 'Thinking...' : 'Send'}</span>
              </button>
              {loading && (
                <button
                  type="button"
                  className="btn btn-secondary composer-send-btn"
                  onClick={cancelActiveRequest}
                  aria-label="Cancel request"
                  title="Cancel active request"
                >
                  <X size={15} />
                  <span className="send-label">Cancel</span>
                </button>
              )}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
