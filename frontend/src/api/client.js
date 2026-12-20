const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const MANUALS_CACHE_TTL_MS = 60_000;
let manualsCacheEntry = null; // { data, expiresAt }
let manualsInflight = null;

function invalidateManualsCache() {
  manualsCacheEntry = null;
}

function createAbortError(message, isUserCancel = false) {
  const err = new Error(message);
  err.name = isUserCancel ? 'AbortError' : 'TimeoutError';
  err.isAborted = isUserCancel;
  return err;
}

async function fetchWithTimeout(url, options = {}, timeoutMs = 30000) {
  const { signal: externalSignal, ...restOptions } = options;
  if (externalSignal?.aborted) {
    throw createAbortError('Request cancelled.', true);
  }

  const controller = new AbortController();
  let abortReason = null;

  const onExternalAbort = () => {
    abortReason = 'user';
    controller.abort();
  };
  externalSignal?.addEventListener('abort', onExternalAbort, { once: true });

  const timerId = setTimeout(() => {
    abortReason = 'timeout';
    controller.abort();
  }, timeoutMs);

  try {
    return await fetch(url, { ...restOptions, signal: controller.signal });
  } catch (err) {
    if (err?.name === 'AbortError') {
      if (abortReason === 'user' || externalSignal?.aborted) {
        throw createAbortError('Request cancelled.', true);
      }
      throw createAbortError(`Request timed out after ${Math.round(timeoutMs / 1000)}s.`, false);
    }
    throw err;
  } finally {
    clearTimeout(timerId);
    externalSignal?.removeEventListener('abort', onExternalAbort);
  }
}

async function fetchGetWithRetry(url, options = {}, timeoutMs = 10000) {
  const retryStatuses = new Set([502, 503, 504]);
  let lastErr = null;
  for (let attempt = 0; attempt < 2; attempt += 1) {
    try {
      const res = await fetchWithTimeout(url, options, timeoutMs);
      if (attempt === 0 && retryStatuses.has(res.status)) {
        await new Promise((r) => setTimeout(r, 1000));
        continue;
      }
      return res;
    } catch (err) {
      lastErr = err;
      if (err?.isAborted || options?.signal?.aborted || attempt === 1) {
        throw err;
      }
      await new Promise((r) => setTimeout(r, 1000));
    }
  }
  throw lastErr;
}

async function handleResponse(res) {
  const text = await res.text();
  let data = {};
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = {};
  }
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    if (typeof data.detail === 'string' && data.detail.trim()) {
      message = data.detail;
    } else if (Array.isArray(data.detail) && data.detail.length > 0) {
      message = data.detail.map((item) => item.msg || JSON.stringify(item)).join('; ');
    } else if (text && !text.trim().startsWith('<')) {
      message = text.trim();
    }
    throw new Error(message);
  }
  return data;
}

export async function checkHealth({ signal } = {}) {
  const res = await fetchGetWithRetry(`${API_BASE}/api/health`, { signal }, 10000);
  return handleResponse(res);
}

export async function identifyAndDiagnose({
  files = [],
  question,
  sessionId = null,
  useOemLibrary = true,
  activeSources = null,
  fileRoles = null,
  signal,
}) {
  const formData = new FormData();
  (files || []).forEach((f) => formData.append('files', f));

  if (question) formData.append('question', question);
  if (sessionId) formData.append('session_id', sessionId);
  formData.append('use_oem_library', String(Boolean(useOemLibrary)));
  if (activeSources !== null && activeSources !== undefined) {
    formData.append('active_sources', JSON.stringify(activeSources));
  }
  if (fileRoles && Object.keys(fileRoles).length > 0) {
    formData.append('file_roles', JSON.stringify(fileRoles));
  }

  const res = await fetchWithTimeout(
    `${API_BASE}/api/identify-and-diagnose`,
    { method: 'POST', body: formData, signal },
    45000
  );
  return handleResponse(res);
}

export async function clarifyGeneration({
  sessionId = null,
  machineType,
  selectedGeneration,
  question,
  brand = null,
  model = null,
  useOemLibrary = true,
  activeSources = null,
  history = [],
  signal,
}) {
  const payload = {
    machine_type: machineType,
    selected_generation: selectedGeneration,
    question,
    use_oem_library: Boolean(useOemLibrary),
    history,
  };
  if (sessionId) payload.session_id = sessionId;
  if (brand) payload.brand = brand;
  if (model) payload.model = model;
  if (activeSources !== null && activeSources !== undefined) {
    payload.active_sources = activeSources;
  }

  const res = await fetchWithTimeout(
    `${API_BASE}/api/clarify`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      signal,
    },
    30000
  );
  return handleResponse(res);
}

export async function submitLocalMachine({
  sessionId,
  question,
  companyName,
  modelNumber,
  purchaseYear,
  extraPhotos = [],
  billFile = null,
  manualFile = null,
  signal,
}) {
  const formData = new FormData();
  formData.append('session_id', sessionId);
  formData.append('question', question);
  formData.append('company_name', companyName || 'Unbranded / Local');
  if (modelNumber) formData.append('model_number', modelNumber);
  if (purchaseYear) formData.append('purchase_year', String(purchaseYear));

  extraPhotos.forEach((file) => formData.append('extra_photos', file));
  if (billFile) formData.append('bill_file', billFile);
  if (manualFile) formData.append('manual_file', manualFile);

  const res = await fetchWithTimeout(
    `${API_BASE}/api/submit-local-machine`,
    { method: 'POST', body: formData, signal },
    45000
  );
  return handleResponse(res);
}

export async function fetchManuals({ signal, forceRefresh = false } = {}) {
  const now = Date.now();
  if (!forceRefresh && manualsCacheEntry && manualsCacheEntry.expiresAt > now) {
    return manualsCacheEntry.data;
  }
  if (!forceRefresh && manualsInflight) {
    return manualsInflight;
  }

  manualsInflight = (async () => {
    try {
      const res = await fetchGetWithRetry(`${API_BASE}/api/manuals`, { signal }, 10000);
      const data = await handleResponse(res);
      manualsCacheEntry = { data, expiresAt: Date.now() + MANUALS_CACHE_TTL_MS };
      return data;
    } finally {
      manualsInflight = null;
    }
  })();

  return manualsInflight;
}

export async function uploadManual({ file, brand, model, machineType, generation, signal }) {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('brand', brand);
  formData.append('model', model);
  formData.append('machine_type', machineType);
  formData.append('generation', generation);

  const res = await fetchWithTimeout(
    `${API_BASE}/api/manuals/upload`,
    { method: 'POST', body: formData, signal },
    45000
  );
  const data = await handleResponse(res);
  invalidateManualsCache();
  return data;
}

export async function fetchPendingLocalMachines({ signal } = {}) {
  const res = await fetchGetWithRetry(`${API_BASE}/api/local/pending`, { signal }, 10000);
  return handleResponse(res);
}
