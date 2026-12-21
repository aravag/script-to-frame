// Shared helpers for all three pages: API calls, status labels, dates, the header port pill.

// Call the JSON API; any non-2xx response becomes an Error with the server's message.
async function api(path, options = {}) {
  const opts = { ...options };
  if (opts.body && !(opts.body instanceof FormData)) {
    opts.headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
    opts.body = JSON.stringify(opts.body);
  }
  let res;
  try {
    res = await fetch(path, opts);
  } catch (e) {
    throw new Error("Can't reach the studio server. Is run.bat still running?");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = data.error || (typeof data.detail === 'string' ? data.detail : null) ||
      (Array.isArray(data.detail) ? data.detail.map(d => d.msg).join('; ') : null) || `HTTP ${res.status}`;
    throw new Error(msg);
  }
  return data;
}

// Escape text before putting it into innerHTML.
function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

// Status -> label and color, matching the design's cards.
function statusInfo(meta) {
  const job = meta.job;
  switch (meta.status) {
    case 'rendered': return { label: 'Rendered', color: 'green' };
    case 'rendering': return { label: `Rendering · ${Math.round(((job && job.progress) || 0) * 100)}%`, color: 'amber', busy: true };
    case 'queued': return { label: 'Queued', color: 'amber', busy: true };
    case 'generating': return { label: 'Writing script', color: 'amber', busy: true };
    case 'script_ready': return { label: 'Script ready', color: 'cyan' };
    case 'error': return { label: 'Error', color: 'red' };
    default: return { label: 'Draft · ramble only', color: '' };
  }
}

function shortDate(iso) {
  if (!iso) return '';
  return new Date(iso).toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}

function dateTime(iso) {
  if (!iso) return '';
  return new Date(iso).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
}

function clock(seconds) {
  if (seconds == null || !isFinite(seconds)) return '0:00';
  const s = Math.max(0, Math.floor(seconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}

function bytes(n) {
  if (n > 1e6) return `${(n / 1e6).toFixed(1)} MB`;
  return `${Math.round(n / 1e3)} KB`;
}

// Small message at the bottom of the screen that fades by itself.
function toast(msg, ms = 2600) {
  const el = document.createElement('div');
  el.className = 'toast';
  el.textContent = msg;
  document.body.appendChild(el);
  setTimeout(() => el.remove(), ms);
}

// Fill in the header pill with the real host:port.
async function initHeader() {
  const pill = document.getElementById('port-pill');
  if (!pill) return null;
  try {
    const info = await api('/api/info');
    pill.innerHTML = `<span class="dot green" aria-hidden="true"></span>localhost:${info.port}`;
    return info;
  } catch {
    pill.innerHTML = '<span class="dot red" aria-hidden="true"></span>offline';
    return null;
  }
}

const ICONS = {
  mic: '<svg aria-hidden="true" width="44" height="44" viewBox="0 0 44 44" fill="none" stroke="#5B6374" stroke-width="2.5" stroke-linecap="round"><rect x="16" y="5" width="12" height="22" rx="6"/><path d="M9 22a13 13 0 0 0 26 0M22 35v6"/></svg>',
  script: '<svg aria-hidden="true" width="44" height="44" viewBox="0 0 44 44" fill="none" stroke="#6CC9D8" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 6h14l8 8v24H12z"/><path d="M26 6v8h8M17 22h12M17 28h12M17 34h7"/></svg>',
  bars: '<svg aria-hidden="true" width="56" height="56" viewBox="0 0 28 28" fill="none" stroke="#F2B84B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 19V13M14 19V9M19 19V15"/></svg>',
  warn: '<svg aria-hidden="true" width="40" height="40" viewBox="0 0 40 40" fill="none" stroke="#E8806F" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 36 34H4z"/><path d="M20 16v8M20 29v.5"/></svg>',
};
