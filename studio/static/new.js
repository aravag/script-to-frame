// New video: pick a ramble source (type / upload / Google Doc), a format, then create the video.

const $ = id => document.getElementById(id);
let source = new URLSearchParams(location.search).get('src') || 'typed';
let format = 'reel';
let videosRoot = '~/ExplainerStudio/videos';

// Show one source pane at a time, like the design's three tabs.
function setSource(src) {
  source = src;
  document.querySelectorAll('#source-tabs button').forEach(b => b.setAttribute('aria-pressed', b.dataset.src === src));
  document.querySelectorAll('[data-pane]').forEach(p => p.hidden = p.dataset.pane !== src);
  $('source-error').hidden = true;
}

function setFormat(fmt) {
  format = fmt;
  document.querySelectorAll('#format-tabs button').forEach(b => b.setAttribute('aria-pressed', b.dataset.fmt === fmt));
}

function showError(id, msg) {
  $(id).textContent = msg;
  $(id).hidden = !msg;
}

// The "Saves to" box shows the real folder the title will become.
function updateSavesTo() {
  const slug = $('title').value.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 60);
  $('saves-to').textContent = `${videosRoot}/${slug || '<title>'}/`;
}

// The ramble text from whichever source is active.
function currentRamble() {
  if (source === 'upload') return $('upload-text').value;
  if (source === 'gdoc') return $('doc-text').value;
  return $('ramble').value;
}

// ---- upload: send the file to the server, which extracts the text (.docx needs Python) ----
async function handleFile(file) {
  if (!file) return;
  showError('source-error', '');
  $('choose').disabled = true;
  $('choose').textContent = 'Reading…';
  try {
    const form = new FormData();
    form.append('file', file);
    const data = await api('/api/extract-file', { method: 'POST', body: form });
    $('file-chip').textContent = `${data.filename}  ·  ${data.text.split(/\s+/).filter(Boolean).length} words`;
    $('upload-text').value = data.text;
    $('upload-result').hidden = false;
    // Use the file name as the title if none was typed.
    if (!$('title').value.trim()) { $('title').value = file.name.replace(/\.[^.]+$/, '').replace(/[_-]+/g, ' '); updateSavesTo(); }
  } catch (e) {
    showError('source-error', e.message);
  } finally {
    $('choose').disabled = false;
    $('choose').textContent = 'Choose a file';
  }
}

// ---- Google Doc: the server fetches the doc's plain-text export ----
async function fetchDoc() {
  const url = $('gdoc').value.trim();
  if (!url) return showError('source-error', 'Paste a Google Doc link first.');
  showError('source-error', '');
  $('fetch-doc').disabled = true;
  $('fetch-doc').textContent = 'Fetching…';
  try {
    const data = await api('/api/fetch-doc', { method: 'POST', body: { url } });
    $('doc-text').value = data.text;
    $('doc-result').hidden = false;
  } catch (e) {
    showError('source-error', e.message);
  } finally {
    $('fetch-doc').disabled = false;
    $('fetch-doc').textContent = 'Fetch text';
  }
}

// ---- create the video and go to its page ----
async function generate() {
  const ramble = currentRamble();
  if (!ramble.trim()) {
    const hint = { typed: 'Type or paste your ramble first.', upload: 'Choose a file first.', gdoc: 'Fetch the doc first.' }[source];
    return showError('submit-error', hint);
  }
  showError('submit-error', '');
  $('generate').disabled = true;
  try {
    const meta = await api('/api/videos', { method: 'POST', body: {
      title: $('title').value, ramble, source, format, pause: $('pause').checked } });
    location.href = `/v/${meta.slug}`;
  } catch (e) {
    showError('submit-error', e.message);
    $('generate').disabled = false;
  }
}

// ---- wire up ----
document.querySelectorAll('#source-tabs button').forEach(b => b.onclick = () => setSource(b.dataset.src));
document.querySelectorAll('#format-tabs button').forEach(b => b.onclick = () => setFormat(b.dataset.fmt));
$('choose').onclick = () => $('file').click();
$('file').onchange = e => handleFile(e.target.files[0]);
$('fetch-doc').onclick = fetchDoc;
$('gdoc').addEventListener('keydown', e => { if (e.key === 'Enter') fetchDoc(); });
$('generate').onclick = generate;
$('title').addEventListener('input', updateSavesTo);

// Drag and drop onto the upload box.
const drop = $('drop');
['dragenter', 'dragover'].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add('over'); }));
['dragleave', 'drop'].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove('over'); }));
drop.addEventListener('drop', e => handleFile(e.dataTransfer.files[0]));

setSource(source);
initHeader().then(info => { if (info) { videosRoot = info.videos_root; updateSavesTo(); } });
