import React from 'react';
import { ShieldCheck, FileCheck2, AlertTriangle } from 'lucide-react';

const CONFIG = {
  verified_oem_manual: {
    label: 'Verified OEM Manual',
    className: 'badge-green',
    Icon: ShieldCheck,
  },
  user_uploaded_manual: {
    label: 'User-Uploaded Manual',
    className: 'badge-blue',
    Icon: FileCheck2,
  },
  generic_architecture_fallback: {
    label: 'Architecture-Matched Generic Guide',
    className: 'badge-amber',
    Icon: AlertTriangle,
  },
};

export default function TrustBadge({ tier = 'verified_oem_manual' }) {
  const { label, className, Icon } = CONFIG[tier] || CONFIG.generic_architecture_fallback;
  return (
    <span className={`badge ${className}`}>
      <Icon size={14} />
      {label}
    </span>
  );
}
