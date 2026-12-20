import React from 'react';

export default function Navbar({ activePage, onNavigate }) {
  const links = [
    { id: 'home', label: 'Overview', shortLabel: 'Home' },
    { id: 'diagnose', label: 'Scan & Diagnose', shortLabel: 'Scan' },
    { id: 'library', label: 'Manual Library', shortLabel: 'Library' },
  ];

  return (
    <header className="navbar">
      <div className="brand" onClick={() => onNavigate('home')}>
        <img src="/logo.svg" alt="FixGen AI logo" />
        <span>FIXGEN AI</span>
      </div>
      <nav className="nav-links">
        {links.map((link) => (
          <button
            key={link.id}
            className={`nav-btn ${activePage === link.id ? 'active' : ''}`}
            onClick={() => onNavigate(link.id)}
          >
            <span className="nav-label-full">{link.label}</span>
            <span className="nav-label-short">{link.shortLabel}</span>
          </button>
        ))}
      </nav>
    </header>
  );
}
