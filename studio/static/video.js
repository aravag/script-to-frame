// Video page: player, render controls with live progress, and the Script / Ramble / Log / Versions tabs.

const $ = id => document.getElementById(id);
const slug = decodeURIComponent(location.pathname.split('/').pop());
const params = new URLSearchParams(location.search);

let data = null;            // last GET /api/videos/<slug>
let format = 'reel';
let selected = null;        // render file name shown in the player
let yamlDirty = false;      // true while the editor has unsaved changes
let polling = null;         // { id, since } of the job being watched
let liveLog = [];           // log lines of the watched job
let firstLoad = true;       // the format picker starts from meta.json once, then follows clicks

const QUALITY_LABEL = { draft: '480p · 15 fps', final: '1080p · 60 fps' };

// ---- loading ---------------------------------------------------------------------

async function load() {
  try {
    data = await api(`/api/videos/${encodeURIComponent(slug)}`);
  } catch (e) {
    $('title').textContent = 'Video not found';
    showBox('page-error', `${e.message}\n\nGo back to All videos and pick another one.`);
    return;
  }
  $('content').hidden = false;
  document.title = `${data.title} · Explainer Studio`;
  if (!selected || !data.renders.some(r => r.name === selected)) selected = data.latest_render || (data.renders[0] || {}).name || null;
  if (firstLoad) { setFormat(data.format, false); firstLoad = false; }
  renderHeader();
  renderPlayer();
  renderEditor();
  renderRamble();
  renderVersions();
  renderJob();
  // Keep watching a render that is queued or running.
  const job = data.job;
  if (job && (!polling || polling.id !== job.id)) watch(job.id);
}

function showBox(id, msg) {
  $(id).textContent = msg || '';
  $(id).hidden = !msg;
}

// ---- header: title + status pill ("Rendered · v3") ---------------------------------

function renderHeader() {
  $('title').textContent = data.title;
  const s = statusInfo(data);
  const pill = $('status-pill');
  pill.className = `pill ${s.color}`;
  const v = data.script_version ? ` · v${data.script_version}` : '';
  pill.innerHTML = `<span class="dot ${s.color} ${s.busy ? 'pulse' : ''}" aria-hidden="true"></span>${esc(s.label + v)}`;
  pill.hidden = false;
}

// ---- player --------------------------------------------------------------------------

function renderPlayer() {
  const video = $('video');
  const render = data.renders.find(r => r.name === selected);
  const dl = $('dl-mp4');
  if (!render) {
    // No render yet: say what to do, and keep the download disabled.
    video.hidden = true;
    video.removeAttribute('src');
    $('placeholder').hidden = false;
    $('ph-title').textContent = data.job ? 'Rendering…' : 'No render yet';
    $('ph-sub').textContent = data.job ? 'The video appears here when the render finishes.' : 'Render a draft to preview it here.';
    $('play').disabled = true;
    dl.setAttribute('aria-disabled', 'true');
    dl.removeAttribute('href');
    $('file-meta').innerHTML = `<span class="path">${esc(data.folder)}</span>`;
  } else {
    const src = `/files/${encodeURIComponent(slug)}/renders/${encodeURIComponent(render.name)}?t=${encodeURIComponent(render.modified)}`;
    // The thumbnail doubles as the poster frame, so the player isn't a black box before Play.
    if (video.dataset.src !== src) { video.poster = data.thumb || ''; video.src = src; video.dataset.src = src; }
    video.hidden = false;
    $('placeholder').hidden = true;
    $('play').disabled = false;
    dl.href = `/files/${encodeURIComponent(slug)}/renders/${encodeURIComponent(render.name)}?download=1`;
    dl.setAttribute('aria-disabled', 'false');
    $('file-meta').innerHTML = `<span>${esc(render.name)}</span><span>${QUALITY_LABEL[render.quality]}</span>
      <span>${bytes(render.size)}</span><span class="path">${esc(data.folder)}</span>`;
  }
  const ds = $('dl-script');
  if (data.script) { ds.href = `/files/${encodeURIComponent(slug)}/script.yaml?download=1`; ds.setAttribute('aria-disabled', 'false'); }
  else { ds.removeAttribute('href'); ds.setAttribute('aria-disabled', 'true'); }
}

// Custom control bar from the design: play/pause, a seek track, and "0:48 / 2:41".
function initPlayerControls() {
  const video = $('video');
  const playPath = '<path d="M5 3l10 6-10 6z"/>';
  const pausePath = '<path d="M5 3h3v12H5zM10 3h3v12h-3z"/>';
  const tick = () => {
    $('time').textContent = `${clock(video.currentTime)} / ${clock(video.duration)}`;
    $('track-fill').style.width = video.duration ? `${(video.currentTime / video.duration) * 100}%` : '0';
  };
  $('play').onclick = () => (video.paused ? video.play() : video.pause());
  video.addEventListener('play', () => { $('play-icon').innerHTML = pausePath; $('play').setAttribute('aria-label', 'Pause'); });
  video.addEventListener('pause', () => { $('play-icon').innerHTML = playPath; $('play').setAttribute('aria-label', 'Play'); });
  video.addEventListener('timeupdate', tick);
  video.addEventListener('loadedmetadata', tick);
  video.addEventListener('click', () => $('play').click());
  $('track-hit').onclick = e => {
    if (!video.duration) return;
    const box = e.currentTarget.getBoundingClientRect();
    video.currentTime = ((e.clientX - box.left) / box.width) * video.duration;
  };
}

// ---- tabs --------------------------------------------------------------------------------

function setTab(tab) {
  document.querySelectorAll('#tabs button').forEach(b => b.setAttribute('aria-pressed', b.dataset.tab === tab));
  document.querySelectorAll('[data-pane]').forEach(p => p.hidden = p.dataset.pane !== tab);
  if (tab === 'log') scrollLog();
}

// ---- script editor ---------------------------------------------------------------------

function renderEditor() {
  // Never overwrite what is being typed.
  if (!yamlDirty) $('yaml').value = data.script;
  const v = data.script_version;
  $('save-state').textContent = yamlDirty ? 'Unsaved changes' : (v ? `Current: v${v}` : '');
}

async function saveScript(thenRender) {
  const yaml = $('yaml').value;
  if (!yaml.trim()) return toast('The script is empty.');
  try {
    const res = await api(`/api/videos/${encodeURIComponent(slug)}/script`, { method: 'PUT', body: { yaml, note: 'edited by hand' } });
    yamlDirty = false;
    toast(`Saved as v${res.version}`);
    await load();
    if (thenRender) startRender('draft');
  } catch (e) {
    toast(`Couldn't save: ${e.message}`, 5000);
  }
}

// ---- ramble -------------------------------------------------------------------------------

function renderRamble() {
  const src = { typed: 'typed in the browser', upload: 'uploaded file', gdoc: 'Google Doc' }[data.source] || data.source;
  $('ramble-label').textContent = `Original ramble · ramble.txt · ${src}`;
  $('ramble').textContent = data.ramble || '(empty)';
}

// ---- versions + renders list ----------------------------------------------------------------

function renderVersions() {
  const versions = [...data.versions].reverse();
  $('versions').innerHTML = versions.length ? `<div class="list">${versions.map(v => `
    <div class="list-item">
      <div class="l"><span class="name">${esc(v.name)}${v.version === data.script_version ? '<span class="tag">current</span>' : ''}</span>
        <span class="sub">${esc(v.note || '')}${v.note ? ' · ' : ''}${dateTime(v.modified)}</span></div>
      <div class="r">
        <a class="mini" href="/files/${encodeURIComponent(slug)}/versions/${v.name}" target="_blank" rel="noopener">View</a>
        <button class="mini" data-load="${v.version}">Load into editor</button>
      </div>
    </div>`).join('')}</div>` : '<p class="muted-note">No script yet. Every save shows up here.</p>';
  document.querySelectorAll('[data-load]').forEach(b => b.onclick = async () => {
    const res = await api(`/api/videos/${encodeURIComponent(slug)}/versions/${b.dataset.load}`);
    $('yaml').value = res.yaml;
    yamlDirty = true;
    renderEditor();
    setTab('script');
    toast(`Loaded v${res.version}. Save to make it the current script.`);
  });

  $('renders').innerHTML = data.renders.length ? `<div class="list">${data.renders.map(r => `
    <div class="list-item">
      <div class="l"><span class="name">${esc(r.name)}${r.name === selected ? '<span class="tag">playing</span>' : ''}</span>
        <span class="sub">${QUALITY_LABEL[r.quality]} · ${bytes(r.size)} · ${dateTime(r.modified)}</span></div>
      <div class="r">
        <button class="mini" data-play="${esc(r.name)}">Play</button>
        <a class="mini" href="/files/${encodeURIComponent(slug)}/renders/${encodeURIComponent(r.name)}?download=1">Download</a>
      </div>
    </div>`).join('')}</div>` : '<p class="muted-note">No renders yet.</p>';
  document.querySelectorAll('[data-play]').forEach(b => b.onclick = () => {
    selected = b.dataset.play;
    renderPlayer();
    renderVersions();
    $('video').play();
  });
}

// ---- rendering: start, watch, cancel -----------------------------------------------------------

function setFormat(fmt, save = true) {
  format = fmt;
  document.querySelectorAll('#format-tabs button').forEach(b => b.setAttribute('aria-pressed', b.dataset.fmt === fmt));
  if (save) api(`/api/videos/${encodeURIComponent(slug)}/format`, { method: 'PUT', body: { format: fmt } }).catch(() => {});
}

async function startRender(quality) {
  showBox('render-error', '');
  try {
    const job = await api(`/api/videos/${encodeURIComponent(slug)}/render`, { method: 'POST', body: { format, quality } });
    watch(job.id);
    setTab('log');
    await load();
  } catch (e) {
    showBox('render-error', e.message);
  }
}

// Poll the job every 0.7 s, appending only new log lines; reload the page data when it ends.
function watch(jobId) {
  polling = { id: jobId, since: 0 };
  liveLog = [];
  const step = async () => {
    if (!polling || polling.id !== jobId) return;
    let job;
    try {
      job = await api(`/api/jobs/${jobId}?since=${polling.since}`);
    } catch (e) {
      polling = null;
      return load();
    }
    liveLog.push(...job.log);
    polling.since = job.log_total;
    showProgress(job);
    drawLog(liveLog);
    if (job.state === 'queued' || job.state === 'running') return setTimeout(step, 700);
    polling = null;
    if (job.state === 'done') { selected = job.output; toast(`Saved ${job.output}`); }
    if (job.state === 'cancelled') toast('Render cancelled');
    await load();
  };
  step();
}

function showProgress(job) {
  const active = job && (job.state === 'queued' || job.state === 'running');
  $('progress').hidden = !active;
  $('render-draft').disabled = $('render-final').disabled = $('save-render').disabled = !!active;
  if (!active) return;
  $('progress-step').textContent = job.state === 'queued' ? 'Queued, waiting for the current render' :
    `${job.quality === 'final' ? 'Final' : 'Draft'} ${job.format} · ${job.step || 'starting'}`;
  $('progress-time').textContent = `${Math.round(job.progress * 100)}% · ${clock(job.elapsed)}`;
  $('progress-fill').style.width = `${Math.round(job.progress * 100)}%`;
}

// Show the job state from the last page load (when no live poll is running).
function renderJob() {
  if (!polling) {
    showProgress(data.job);
    drawLog(data.last_job ? data.last_job.log : (data.log ? data.log.trimEnd().split('\n') : []));
  }
  // A failed render keeps its error visible here until the next render.
  showBox('render-error', data.status === 'error' && data.last_error ? `Last render failed: ${data.last_error}` : '');
}

function drawLog(lines) {
  const log = $('log');
  if (!lines.length) {
    log.innerHTML = '<span class="dim">No render yet. Output from Blueprint streams here while it runs.</span>';
    return;
  }
  log.innerHTML = lines.map(l => {
    const cls = /^(saved|done)\b/.test(l) ? 'ok' : /^(error|cancelled)\b|Traceback|Error/.test(l) ? 'err' : '';
    return `<div class="${cls}">${esc(l)}</div>`;
  }).join('');
  scrollLog();
}

function scrollLog() {
  const log = $('log');
  log.scrollTop = log.scrollHeight;
}

// ---- wire up ------------------------------------------------------------------------------------

document.querySelectorAll('#tabs button').forEach(b => b.onclick = () => setTab(b.dataset.tab));
document.querySelectorAll('#format-tabs button').forEach(b => b.onclick = () => setFormat(b.dataset.fmt));
$('yaml').addEventListener('input', () => { yamlDirty = true; renderEditor(); });
$('save').onclick = () => saveScript(false);
$('save-render').onclick = () => saveScript(true);
$('render-draft').onclick = () => startRender('draft');
$('render-final').onclick = () => startRender('final');
$('cancel').onclick = async () => { if (polling) await api(`/api/jobs/${polling.id}/cancel`, { method: 'POST' }).catch(e => toast(e.message)); };
$('open-folder').onclick = () => api(`/api/videos/${encodeURIComponent(slug)}/open-folder`, { method: 'POST' }).catch(e => toast(e.message));
window.addEventListener('beforeunload', e => { if (yamlDirty) { e.preventDefault(); e.returnValue = ''; } });

initPlayerControls();
setTab(params.get('tab') || 'script');
initHeader();
load();
