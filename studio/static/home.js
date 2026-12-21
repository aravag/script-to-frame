// Home: the grid of videos with filter chips. Refreshes itself while anything is rendering.

const FILTERS = [
  { id: 'all', label: 'All', test: () => true },
  { id: 'rendered', label: 'Rendered', test: m => m.status === 'rendered' },
  { id: 'progress', label: 'In progress', test: m => ['queued', 'rendering', 'generating'].includes(m.status) },
  { id: 'drafts', label: 'Drafts', test: m => ['draft', 'script_ready', 'error'].includes(m.status) },
];

let videos = [];
let filter = new URLSearchParams(location.search).get('filter') || 'all';
let loadError = null;

// Draw the filter chips; "All" shows the count like the design ("All · 4").
function renderChips() {
  document.getElementById('chips').innerHTML = FILTERS.map(f => {
    const n = videos.filter(f.test).length;
    const text = f.id === 'all' ? `All · ${n}` : (n ? `${f.label} · ${n}` : f.label);
    return `<button class="chip" aria-pressed="${f.id === filter}" data-f="${f.id}">${text}</button>`;
  }).join('');
  document.querySelectorAll('.chip').forEach(b => b.onclick = () => { filter = b.dataset.f; render(); });
}

// The picture at the top of a card: the real thumbnail if there is one, otherwise an icon for its stage.
function thumbHtml(m) {
  if (m.thumb) return `<img src="${esc(m.thumb)}" alt="">`;
  if (m.status === 'error') return ICONS.warn;
  if (m.status === 'draft') return ICONS.mic;
  if (m.status === 'script_ready') return ICONS.script;
  return ICONS.bars;
}

function cardHtml(m) {
  const s = statusInfo(m);
  const right = [m.duration ? clock(m.duration) : null, shortDate(m.updated)].filter(Boolean).join(' · ');
  const progress = m.status === 'rendering'
    ? `<div class="bar"><div style="width:${Math.round(((m.job && m.job.progress) || 0) * 100)}%"></div></div>` : '';
  return `<a href="/v/${esc(m.slug)}" class="card">
    <div class="thumb blueprint-bg">${thumbHtml(m)}</div>
    <div class="card-body">
      <span class="card-title">${esc(m.title)}</span>
      <div style="display:flex;flex-direction:column;gap:8px">
        <div class="card-meta">
          <span class="status ${s.color}"><span class="dot ${s.color} ${s.busy ? 'pulse' : ''}" aria-hidden="true"></span>${esc(s.label)}</span>
          <span>${esc(right)}</span>
        </div>
        ${progress}
      </div>
    </div>
  </a>`;
}

function render() {
  renderChips();
  const list = document.getElementById('list');
  const strip = document.getElementById('new-strip');
  // Server unreachable: say so instead of showing an empty page.
  if (loadError) {
    list.innerHTML = `<div class="empty">${ICONS.warn}<span class="big">Couldn't load your videos</span><p>${esc(loadError)}</p></div>`;
    strip.hidden = true;
    return;
  }
  // No videos at all: one friendly empty state with the main action.
  if (!videos.length) {
    list.innerHTML = `<div class="empty blueprint-bg">${ICONS.mic}<span class="big">No videos yet</span>
      <p>Start with a ramble: type it, drop in your Wispr Flow file, or paste a Google Doc link.</p>
      <a href="/new" class="btn primary big">Start your first video</a></div>`;
    strip.hidden = true;
    return;
  }
  strip.hidden = false;
  const shown = videos.filter(FILTERS.find(f => f.id === filter).test);
  list.innerHTML = shown.length
    ? `<div class="grid ${shown.length < 4 ? 'few' : ''}">${shown.map(cardHtml).join('')}</div>`
    : `<div class="empty"><span class="big">Nothing here</span><p>No videos match this filter.</p></div>`;
}

// Load the list; poll every 1.5 s while something is rendering, otherwise every 10 s.
async function load() {
  try {
    videos = await api('/api/videos');
    loadError = null;
  } catch (e) {
    loadError = e.message;
  }
  render();
  const busy = videos.some(m => statusInfo(m).busy);
  setTimeout(load, busy ? 1500 : 10000);
}

initHeader();
load();
