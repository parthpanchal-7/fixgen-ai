import React, { Suspense, lazy, useEffect, useState } from 'react';
import { X } from 'lucide-react';
import Navbar from './components/common/Navbar';
import HomePage from './pages/HomePage';
import DiagnosePage from './pages/DiagnosePage';
import { checkHealth } from './api/client';

const LibraryPage = lazy(() => import('./pages/LibraryPage'));

export default function App() {
  const [page, setPage] = useState('diagnose');
  const [wakingServer, setWakingServer] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    let dismissed = false;
    const slowTimer = setTimeout(() => {
      if (!dismissed) setWakingServer(true);
    }, 2500);

    checkHealth({ signal: controller.signal })
      .catch(() => {
        // Silent wake-up ping; ignore errors on initial mount
      })
      .finally(() => {
        dismissed = true;
        clearTimeout(slowTimer);
        setWakingServer(false);
      });

    return () => {
      dismissed = true;
      clearTimeout(slowTimer);
      controller.abort();
    };
  }, []);

  return (
    <div>
      <Navbar activePage={page} onNavigate={setPage} />
      {wakingServer && (
        <div className="container" style={{ paddingBottom: 0 }}>
          <div className="pill" style={{ justifyContent: 'space-between', width: 'fit-content' }}>
            <span>Waking up server...</span>
            <button
              type="button"
              className="source-remove"
              onClick={() => setWakingServer(false)}
              aria-label="Dismiss server wake-up notice"
            >
              <X size={13} />
            </button>
          </div>
        </div>
      )}
      <main className={page === 'diagnose' ? 'container container-wide' : 'container'}>
        {page === 'home' && <HomePage onStart={() => setPage('diagnose')} />}
        {page === 'diagnose' && <DiagnosePage />}
        {page === 'library' && (
          <Suspense fallback={<div className="card muted">Loading manual library...</div>}>
            <LibraryPage />
          </Suspense>
        )}
      </main>
    </div>
  );
}
