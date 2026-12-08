import * as store from './store.js';
import { MeetingRecorder, recordingSupported, speechRecognitionAvailable } from './recorder.js';
import { transcribe, captionsToTranscript, mediaDuration, STT_MODELS } from './transcribe.js';
import { writeNotes, ask, clock, transcriptText, speakerNames, CLAUDE_MODELS } from './ai.js';
import { SegmentPlayer } from './player.js';

const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
const view = $('#view');
const esc = v => String(v == null ? '' : v).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const KINDS = ['General', 'Team meeting', '1:1', 'Stand-up', 'Client or sales call', 'Interview', 'Brainstorm', 'Lecture or class', 'Doctor or advisor appointment'];

let settings = store.loadSettings();
let rec = null;              // active MeetingRecorder
let player = null;           // active SegmentPlayer
let currentTab = 'summary';
const processing = new Map(); // meetingId -> progress message

// ---------- small helpers ----------
function toast(msg, ms = 2600) {
  const t = $('#toast');
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(toast.h);
  toast.h = setTimeout(() => t.classList.remove('show'), ms);
}

function fmtDate(ts) {
  const d = new Date(ts);
  const today = new Date();
  const sameDay = d.toDateString() === today.toDateString();
  const y = new Date(today); y.setDate(today.getDate() - 1);
  const time = d.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
  if (sameDay) return 'Today, ' + time;
  if (d.toDateString() === y.toDateString()) return 'Yesterday, ' + time;
  return d.toLocaleDateString([], { weekday: 'short', day: 'numeric', month: 'short', year: d.getFullYear() === today.getFullYear() ? undefined : 'numeric' }) + ', ' + time;
}

function bytes(n) {
  if (!n) return '0 MB';
  if (n < 1e6) return Math.round(n / 1e3) + ' KB';
  if (n < 1e9) return (n / 1e6).toFixed(1) + ' MB';
  return (n / 1e9).toFixed(2) + ' GB';
}

async function copy(text, what = 'Copied') {
  try { await navigator.clipboard.writeText(text); toast(what); }
  catch (e) {
    const ta = document.createElement('textarea');
    ta.value = text; document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); toast(what); } catch (e2) { toast('Copy is blocked here'); }
    ta.remove();
  }
}

function download(blob, name) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = name;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 4000);
}

function safeName(s) { return (s || 'meeting').replace(/[^\w\- ]+/g, '').trim().slice(0, 60) || 'meeting'; }

function sttReady() {
  if (settings.sttProvider === 'browser') return true;
  return settings.sttProvider === 'groq' ? !!settings.groqKey : !!settings.openaiKey;
}

// ---------- routing ----------
function route() {
  const h = location.hash.slice(1);
  if (rec && h !== 'record') { location.hash = 'record'; return; }
  if (player && !h.startsWith('m-')) { player.destroy(); player = null; }
  if (h === 'record') return renderRecord();
  if (h.startsWith('m-')) return renderMeeting(h.slice(2));
  return renderHome();
}
window.addEventListener('hashchange', route);

// ---------- home ----------
async function renderHome() {
  const meetings = await store.listMeetings();
  const setupNeeded = !settings.anthropicKey || !sttReady();
  view.innerHTML = `
    <section class="hero">
      <button class="rec-big" id="goRecord" aria-label="Start recording a meeting">
        <span class="rec-dot"></span>
      </button>
      <div class="hero-text">
        <h1>Record a meeting</h1>
        <p>Tap to start. When you stop, you get the transcript, a summary, notes, decisions and action items.</p>
        <label class="link-btn" for="importFile">Or import an audio file</label>
        <input type="file" id="importFile" accept="audio/*,video/mp4,.m4a,.mp3,.wav,.webm,.ogg,.aac" hidden>
      </div>
    </section>
    ${!recordingSupported() ? `<div class="notice warn">This browser cannot record audio. On iPhone use Safari (iOS 14.5 or later); on Android use Chrome.</div>` : ''}
    ${setupNeeded ? `<div class="notice"><strong>One-time setup:</strong> add ${!settings.anthropicKey ? 'a Claude API key' : ''}${!settings.anthropicKey && !sttReady() ? ' and ' : ''}${!sttReady() ? 'a transcription key' : ''} so recordings can be turned into notes. <button class="link-btn" data-act="settings">Open settings</button></div>` : ''}
    <section class="library">
      <div class="lib-head">
        <h2>Meetings</h2>
        ${meetings.length > 3 ? `<input type="search" id="search" placeholder="Search meetings" aria-label="Search meetings">` : ''}
      </div>
      <ul class="mlist" id="mlist">${meetings.length ? meetings.map(meetingRow).join('') : `<li class="empty">Your recorded meetings will appear here.</li>`}</ul>
    </section>`;
  $('#goRecord').onclick = () => { location.hash = 'record'; };
  $('#importFile').onchange = e => importFile(e.target.files[0]);
  const s = $('#search');
  if (s) s.oninput = () => {
    const q = s.value.trim().toLowerCase();
    $$('#mlist li[data-id]').forEach(li => { li.hidden = q && !li.dataset.search.includes(q); });
  };
}

function statusLabel(m) {
  const p = processing.get(m.id);
  if (p) return p;
  return {
    recording: 'Recording…', recorded: 'Not processed yet', transcribing: 'Waiting to transcribe',
    summarizing: 'Waiting to summarise', error: 'Needs attention', done: '',
  }[m.status] || '';
}

function meetingRow(m) {
  const title = (m.notes && m.notes.title) || m.title || 'Untitled meeting';
  const sub = (m.notes && m.notes.tldr) || statusLabel(m);
  const openActions = m.notes ? m.notes.action_items.filter((a, i) => !(m.actionsDone || {})[i]).length : 0;
  const search = [title, m.attendees, m.notes && m.notes.tldr, m.notes && m.notes.summary].join(' ').toLowerCase();
  return `<li data-id="${esc(m.id)}" data-search="${esc(search)}">
    <a href="#m-${esc(m.id)}">
      <span class="mrow-top"><span class="mtitle">${esc(title)}</span><span class="mdur">${esc(clock(m.duration))}</span></span>
      <span class="mmeta">${esc(fmtDate(m.createdAt))}${m.kind && m.kind !== 'General' ? ' · ' + esc(m.kind) : ''}${openActions ? ` · <b>${openActions} to do</b>` : ''}</span>
      ${sub ? `<span class="msub ${m.status === 'error' ? 'bad' : ''}">${esc(sub)}</span>` : ''}
    </a></li>`;
}

async function importFile(file) {
  if (!file) return;
  const id = store.newId();
  const duration = await mediaDuration(file);
  const blob = file.slice(0, file.size, file.type || 'audio/mp4');
  await store.putChunk(id, 0, 0, blob);
  const m = {
    id, createdAt: file.lastModified && file.lastModified < Date.now() ? file.lastModified : Date.now(),
    title: file.name.replace(/\.[^.]+$/, ''), kind: 'General', attendees: '', duration,
    segments: [{ seg: 0, start: 0, duration }], mime: blob.type, source: 'import', fileName: file.name,
    bookmarks: [], captions: [], status: 'recorded',
  };
  await store.saveMeeting(m);
  location.hash = 'm-' + id;
  if (settings.sttProvider === 'browser') { toast('Phone-only transcription cannot read files: choose OpenAI or Groq in Settings', 5000); return; }
  if (settings.autoProcess) processMeeting(id);
}

// ---------- recording ----------
function renderRecord() {
  if (rec) return renderRecording();
  view.innerHTML = `
    <section class="prep">
      <h1>New recording</h1>
      <label class="field">What is it? <span class="opt">(optional)</span>
        <input type="text" id="mTitle" placeholder="e.g. Weekly planning with design team" autocomplete="off">
      </label>
      <label class="field">Kind of meeting
        <select id="mKind">${KINDS.map(k => `<option>${esc(k)}</option>`).join('')}</select>
      </label>
      <label class="field">Who's there, or anything Claude should know <span class="opt">(optional)</span>
        <textarea id="mAttendees" rows="2" placeholder="e.g. Me, Priya (PM), Tom (client). Deciding launch date."></textarea>
      </label>
      <button class="rec-big wide" id="startRec"><span class="rec-dot"></span><span>Start recording</span></button>
      <p class="hint center">Keep this screen open while recording: the screen stays on automatically. Let people know they are being recorded.</p>
    </section>`;
  $('#startRec').onclick = startRecording;
}

async function startRecording() {
  if (!recordingSupported()) { toast('This browser cannot record audio'); return; }
  const id = store.newId();
  const m = {
    id, createdAt: Date.now(),
    title: $('#mTitle').value.trim(), kind: $('#mKind').value, attendees: $('#mAttendees').value.trim(),
    duration: 0, segments: [], source: 'recording', bookmarks: [], captions: [], status: 'recording',
  };
  const wantCaptions = (settings.liveCaptions || settings.sttProvider === 'browser') && speechRecognitionAvailable();
  const r = new MeetingRecorder(id, {
    liveCaptions: wantCaptions,
    language: settings.language,
    onLevel: lvl => drawLevel(lvl),
    onTick: t => { const el = $('#recTime'); if (el) el.textContent = clock(t); autosave(t); },
    onCaption: (caps, interim) => showCaptions(caps, interim),
    onWarning: msg => { const w = $('#recWarn'); if (w) { w.textContent = msg; w.hidden = false; } },
  });
  try {
    await r.start();
  } catch (e) {
    toast(e.name === 'NotAllowedError' ? 'Microphone permission was refused. Allow it in your browser settings.' : 'Could not start the microphone: ' + e.message, 6000);
    return;
  }
  rec = r;
  rec.meeting = m;
  m.mime = r.mime;
  await store.saveMeeting(m);
  store.askPersistent();
  levels.length = 0;
  renderRecording();
}

let lastSave = 0;
function autosave(t) {
  if (!rec || Date.now() - lastSave < 5000) return;
  lastSave = Date.now();
  const res = rec.result();
  Object.assign(rec.meeting, { duration: t, segments: res.segments.map((s, i, a) => (i === a.length - 1 ? { ...s, duration: t - s.start } : s)), captions: res.captions });
  store.saveMeeting(rec.meeting).catch(() => {});
}

function renderRecording() {
  const m = rec.meeting;
  view.innerHTML = `
    <section class="recording ${rec.state}">
      <p class="rec-state"><span class="pulse"></span><span id="recState">${rec.state === 'paused' ? 'Paused' : 'Recording'}</span>${m.title ? ' · ' + esc(m.title) : ''}</p>
      <p class="rec-time" id="recTime">${clock(rec.elapsed())}</p>
      <div class="wave"><canvas id="wave"></canvas></div>
      <p class="notice warn" id="recWarn" hidden></p>
      <div class="rec-ctl">
        <button class="btn ghost round" id="pauseBtn">${rec.state === 'paused' ? 'Resume' : 'Pause'}</button>
        <button class="stop-btn" id="stopBtn" aria-label="Stop and save"><span></span></button>
        <button class="btn ghost round" id="markBtn">Mark</button>
      </div>
      <p class="hint center" id="marks">${m.bookmarks.length ? m.bookmarks.length + ' moment' + (m.bookmarks.length > 1 ? 's' : '') + ' marked' : 'Tap Mark at an important moment'}</p>
      <div class="captions" id="captions" ${rec.wantCaptions ? '' : 'hidden'}><p class="muted">Live captions will appear here…</p></div>
    </section>`;
  $('#pauseBtn').onclick = () => {
    if (rec.state === 'paused') rec.resume(); else rec.pause();
    $('#pauseBtn').textContent = rec.state === 'paused' ? 'Resume' : 'Pause';
    $('#recState').textContent = rec.state === 'paused' ? 'Paused' : 'Recording';
    $('.recording').className = 'recording ' + rec.state;
  };
  $('#markBtn').onclick = () => {
    m.bookmarks.push({ t: rec.elapsed(), note: '' });
    $('#marks').textContent = m.bookmarks.length + ' moment' + (m.bookmarks.length > 1 ? 's' : '') + ' marked';
    toast('Marked at ' + clock(rec.elapsed()));
    if (navigator.vibrate) navigator.vibrate(30);
  };
  $('#stopBtn').onclick = stopRecording;
  sizeWave();
}

const levels = [];
function sizeWave() {
  const c = $('#wave');
  if (!c) return;
  const r = c.getBoundingClientRect();
  c.width = Math.round(r.width * devicePixelRatio);
  c.height = Math.round(r.height * devicePixelRatio);
}
window.addEventListener('resize', sizeWave);

function drawLevel(lvl) {
  const c = $('#wave');
  if (!c) return;
  levels.push(lvl);
  const bar = 6 * devicePixelRatio, gap = 3 * devicePixelRatio;
  const n = Math.floor(c.width / (bar + gap));
  while (levels.length > n) levels.shift();
  const g = c.getContext('2d');
  g.clearRect(0, 0, c.width, c.height);
  g.fillStyle = getComputedStyle(document.documentElement).getPropertyValue(rec && rec.state === 'paused' ? '--grey' : '--rec').trim() || '#e0322b';
  const mid = c.height / 2;
  levels.forEach((v, i) => {
    const h = Math.max(bar, Math.pow(v, 0.7) * c.height * 0.9);
    const x = c.width - (levels.length - i) * (bar + gap);
    g.beginPath();
    if (g.roundRect) g.roundRect(x, mid - h / 2, bar, h, bar / 2); else g.rect(x, mid - h / 2, bar, h);
    g.fill();
  });
}

function showCaptions(caps, interim) {
  const el = $('#captions');
  if (!el) return;
  const last = caps.slice(-4).map(c => `<p><time>${clock(c.t)}</time> ${esc(c.text)}</p>`).join('');
  el.innerHTML = last + (interim ? `<p class="muted">${esc(interim)}</p>` : '');
}

async function stopRecording() {
  const btn = $('#stopBtn');
  btn.disabled = true;
  const m = rec.meeting;
  const res = await rec.stop();
  rec = null;
  Object.assign(m, { duration: res.duration, segments: res.segments, captions: res.captions, status: 'recorded' });
  await store.saveMeeting(m);
  location.hash = 'm-' + m.id;
  if (settings.autoProcess) processMeeting(m.id);
}

// ---------- processing ----------
async function processMeeting(id) {
  if (processing.has(id)) return;
  processing.set(id, 'Starting…');
  let m = await store.getMeeting(id);
  if (!m) { processing.delete(id); return; }
  const update = async (patch, msg) => {
    Object.assign(m, patch);
    if (msg != null) processing.set(id, msg);
    await store.saveMeeting(m);
    refreshProgress(id);
  };
  try {
    if (!m.transcript || !m.transcript.length) {
      const useCaptions = settings.sttProvider === 'browser' || (!sttReady() && m.captions && m.captions.length);
      if (useCaptions) {
        if (!m.captions || !m.captions.length) throw Object.assign(new Error('No live captions were captured for this recording. Choose OpenAI or Groq in Settings to transcribe the audio.'), { stage: 'transcribing' });
        await update({ status: 'transcribing', error: '' }, 'Using live captions…');
        await update({ transcript: captionsToTranscript(m.captions, m.duration), sttUsed: 'Phone live captions' });
      } else {
        await update({ status: 'transcribing', error: '' }, 'Getting audio ready…');
        const segAudio = await store.getSegments(id);
        const info = new Map((m.segments || []).map(s => [s.seg, s]));
        const segs = segAudio.map(s => ({ blob: s.blob, start: info.get(s.seg)?.start || 0, duration: info.get(s.seg)?.duration || 0 }));
        if (!segs.length) throw new Error('No audio was saved for this meeting.');
        const transcript = await transcribe(segs, settings, p => { processing.set(id, p.message); refreshProgress(id); });
        const model = settings.sttProvider === 'groq' ? settings.groqModel : settings.openaiModel;
        await update({ transcript, sttUsed: (settings.sttProvider === 'groq' ? 'Groq ' : 'OpenAI ') + model });
      }
    }
    await update({ status: 'summarizing', error: '' }, 'Claude is reading the transcript…');
    const { notes, model } = await writeNotes(m, settings, p => {
      processing.set(id, p.chars ? `Claude is writing your notes… ${Math.round(p.chars / 100) / 10}k characters` : p.message);
      refreshProgress(id);
    });
    processing.delete(id);
    await update({ notes, model, status: 'done', error: '' });
    toast('Notes are ready');
  } catch (e) {
    processing.delete(id);
    await update({ status: 'error', error: e.message || String(e) });
  }
  if (location.hash === '#m-' + id) renderMeeting(id, true);
  else if (location.hash === '' || location.hash === '#home') renderHome();
}

function refreshProgress(id) {
  const el = $(`[data-progress="${CSS.escape(id)}"]`);
  if (el) el.textContent = processing.get(id) || '';
  const row = $(`#mlist li[data-id="${CSS.escape(id)}"] .msub`);
  if (row && processing.get(id)) row.textContent = processing.get(id);
}

// ---------- meeting view ----------
const TABS = [['summary', 'Summary'], ['actions', 'Actions'], ['notes', 'Notes'], ['transcript', 'Transcript'], ['ask', 'Ask'], ['more', 'More']];

async function renderMeeting(id, keepPlayer) {
  const m = await store.getMeeting(id);
  if (!m) { view.innerHTML = `<p class="empty">This meeting was not found. <a href="#home">All meetings</a></p>`; return; }
  const n = m.notes;
  const title = (n && n.title) || m.title || 'Untitled meeting';
  const busy = processing.has(id);
  view.innerHTML = `
    <article class="meeting" data-id="${esc(id)}">
      <a class="back" href="#home">← All meetings</a>
      <h1 class="mt">${esc(title)}</h1>
      <p class="mmeta">${esc(fmtDate(m.createdAt))} · ${esc(clock(m.duration))}${m.kind && m.kind !== 'General' ? ' · ' + esc(m.kind) : ''}</p>
      ${n ? `<p class="tldr">${esc(n.tldr)}</p>` : ''}
      <div class="player" id="player">
        <button class="play" id="pPlay" aria-label="Play">▶</button>
        <span class="ptime" id="pTime">0:00</span>
        <input type="range" id="pSeek" min="0" max="${Math.max(1, Math.round(m.duration))}" step="1" value="0" aria-label="Position">
        <span class="ptime">${esc(clock(m.duration))}</span>
        <button class="chip" id="pBack" aria-label="Back 15 seconds">−15</button>
        <button class="chip" id="pRate" aria-label="Playback speed">1×</button>
      </div>
      ${!n || busy || m.status === 'error' ? statusPanel(m, busy, !!n) : ''}
      ${n ? `<nav class="tabs" role="tablist">${TABS.map(([k, l]) => `<button role="tab" data-tab="${k}" aria-selected="${k === currentTab}">${l}${k === 'actions' && n.action_items.length ? ` <span class="count">${n.action_items.length}</span>` : ''}</button>`).join('')}</nav>
      <div id="tabBody" class="tab-body"></div>` : (m.transcript && m.transcript.length ? `<h2 class="sec">Transcript</h2><div id="tabBody"></div>` : '')}
      <div class="export">
        ${n ? `<button class="btn" data-act="share">Share notes</button><button class="btn ghost" data-act="copyMd">Copy</button><button class="btn ghost" data-act="dlMd">Download .md</button>` : ''}
        <button class="btn ghost" data-act="dlAudio">Save audio</button>
        ${m.transcript && m.transcript.length ? `<button class="btn ghost" data-act="dlTxt">Transcript .txt</button>` : ''}
        ${n ? `<button class="btn ghost" data-act="reprocess">Rewrite notes</button>` : ''}
        <button class="btn ghost danger" data-act="delete">Delete</button>
      </div>
      ${m.sttUsed || m.model ? `<p class="hint">Transcribed with ${esc(m.sttUsed || '—')}${m.model ? ' · notes by ' + esc(m.model) : ''}</p>` : ''}
    </article>`;
  if (n) {
    $$('.tabs [data-tab]').forEach(b => b.onclick = () => { currentTab = b.dataset.tab; $$('.tabs [data-tab]').forEach(x => x.setAttribute('aria-selected', x === b)); renderTab(m); });
    if (!TABS.some(t => t[0] === currentTab)) currentTab = 'summary';
    renderTab(m);
  } else if (m.transcript && m.transcript.length) {
    renderTranscript(m, $('#tabBody'));
  }
  setupPlayer(m, keepPlayer);
}

function statusPanel(m, busy, hasNotes) {
  if (busy && hasNotes) return `<div class="status slim"><span class="spinner"></span><p data-progress="${esc(m.id)}">${esc(processing.get(m.id))}</p></div>`;
  if (busy) return `<div class="status"><span class="spinner"></span><p data-progress="${esc(m.id)}">${esc(processing.get(m.id))}</p><p class="hint">You can leave this screen; keep the app open until it finishes.</p></div>`;
  if (m.status === 'error') return `<div class="status bad"><p><strong>${hasNotes ? 'Rewriting the notes didn\'t work; the earlier notes are below.' : 'That didn\'t work.'}</strong> ${esc(m.error)}</p><div class="row"><button class="btn primary" data-act="process">Try again</button><button class="btn ghost" data-act="settings">Settings</button></div></div>`;
  return `<div class="status"><p>${m.source === 'import' ? 'Audio imported.' : 'Recording saved.'} Turn it into a transcript and notes when you're ready.</p><div class="row"><button class="btn primary" data-act="process">Transcribe and summarise</button></div></div>`;
}

async function setupPlayer(m, keep) {
  if (player && keep && player.meetingId === m.id) { bindPlayer(); return; }
  if (player) { player.destroy(); player = null; }
  const audio = await store.getSegments(m.id);
  const info = new Map((m.segments || []).map(s => [s.seg, s]));
  const segs = audio.map(s => ({ blob: s.blob, start: info.get(s.seg)?.start || 0, duration: info.get(s.seg)?.duration || 0 }));
  if (!segs.length) { $('#player').hidden = true; return; }
  player = new SegmentPlayer(segs,
    t => {
      const s = $('#pSeek'); if (s && !s.dragging) s.value = Math.round(t);
      const tm = $('#pTime'); if (tm) tm.textContent = clock(t);
      highlightLine(t);
    },
    playing => { const b = $('#pPlay'); if (b) { b.textContent = playing ? '❚❚' : '▶'; b.setAttribute('aria-label', playing ? 'Pause' : 'Play'); } });
  player.meetingId = m.id;
  bindPlayer();
}

function bindPlayer() {
  if (!player) return;
  $('#pPlay').onclick = () => player.toggle();
  $('#pBack').onclick = () => player.skip(-15);
  const rates = [1, 1.25, 1.5, 2];
  $('#pRate').textContent = player.rate + '×';
  $('#pRate').onclick = () => { const r = rates[(rates.indexOf(player.rate) + 1) % rates.length]; player.setRate(r); $('#pRate').textContent = r + '×'; };
  const s = $('#pSeek');
  s.oninput = () => { s.dragging = true; $('#pTime').textContent = clock(+s.value); };
  s.onchange = () => { s.dragging = false; player.seek(+s.value, !player.audio.paused); };
}

function playAt(t) {
  if (!player) return;
  player.seek(Math.max(0, t - 1), true);
  $('#player').scrollIntoView({ block: 'nearest', behavior: 'smooth' });
}

function highlightLine(t) {
  const lines = $$('.tline');
  let cur = null;
  for (const l of lines) { if (+l.dataset.t <= t) cur = l; else break; }
  lines.forEach(l => l.classList.toggle('now', l === cur));
}

const timeLink = t => (t != null && t >= 0 ? `<button class="tlink" data-t="${t}">${esc(clock(t))}</button>` : '');

function renderTab(m) {
  const body = $('#tabBody');
  const n = m.notes;
  const list = (items, empty) => items && items.length ? `<ul class="bul">${items.map(i => `<li>${esc(i)}</li>`).join('')}</ul>` : `<p class="muted">${empty}</p>`;
  if (currentTab === 'summary') {
    body.innerHTML = `
      ${n.summary.split(/\n\s*\n/).map(p => `<p class="prose">${esc(p)}</p>`).join('')}
      <h2 class="sec">Key points</h2>${list(n.key_points, 'None recorded.')}
      <h2 class="sec">Decisions</h2>
      ${n.decisions.length ? `<ul class="cards">${n.decisions.map(d => `<li><p><strong>${esc(d.decision)}</strong></p>${d.rationale ? `<p class="muted">${esc(d.rationale)}</p>` : ''}${timeLink(d.time)}</li>`).join('')}</ul>` : `<p class="muted">No firm decisions were made.</p>`}
      ${n.next_steps.length ? `<h2 class="sec">Next steps</h2>${list(n.next_steps)}` : ''}
      ${n.next_meeting ? `<p class="callout">Next meeting: ${esc(n.next_meeting)}</p>` : ''}`;
  } else if (currentTab === 'actions') {
    const done = m.actionsDone || {};
    const owners = [...new Set(n.action_items.map(a => a.owner || 'Unassigned'))];
    body.innerHTML = n.action_items.length ? `
      <div class="row between"><p class="muted">${n.action_items.filter((a, i) => !done[i]).length} open of ${n.action_items.length}</p><button class="chip" data-act="copyActions">Copy as checklist</button></div>
      ${owners.map(o => `<h2 class="sec">${esc(o)}</h2><ul class="actions">${n.action_items.map((a, i) => (a.owner || 'Unassigned') !== o ? '' : `
        <li class="${done[i] ? 'done' : ''}"><label><input type="checkbox" data-action="${i}" ${done[i] ? 'checked' : ''}><span class="atask">${esc(a.task)}</span></label>
        <span class="ameta">${a.due && a.due !== 'Not set' ? `<span class="tag">Due ${esc(a.due)}</span>` : ''}<span class="tag p-${esc(a.priority)}">${esc(a.priority)}</span>${timeLink(a.time)}</span></li>`).join('')}</ul>`).join('')}`
      : `<p class="muted">No action items came out of this meeting.</p>`;
    $$('[data-action]', body).forEach(cb => cb.onchange = async () => {
      m.actionsDone = m.actionsDone || {};
      if (cb.checked) m.actionsDone[cb.dataset.action] = true; else delete m.actionsDone[cb.dataset.action];
      cb.closest('li').classList.toggle('done', cb.checked);
      const open = n.action_items.filter((a, i) => !m.actionsDone[i]).length;
      const p = $('.row.between .muted', body); if (p) p.textContent = `${open} open of ${n.action_items.length}`;
      await store.saveMeeting(m);
    });
  } else if (currentTab === 'notes') {
    body.innerHTML = n.notes.length ? n.notes.map(s => `
      <section class="topic"><div class="row between"><h2 class="sec">${esc(s.topic)}</h2>${timeLink(s.time)}</div>${list(s.points)}</section>`).join('')
      : `<p class="muted">No detailed notes.</p>`;
  } else if (currentTab === 'transcript') {
    renderTranscript(m, body);
  } else if (currentTab === 'ask') {
    renderAsk(m, body);
  } else if (currentTab === 'more') {
    const names = speakerNames(m);
    body.innerHTML = `
      <h2 class="sec">Follow-up email</h2>
      <div class="email"><p><strong>${esc(n.follow_up_email.subject)}</strong></p><pre>${esc(n.follow_up_email.body)}</pre>
      <div class="row"><button class="chip" data-act="copyEmail">Copy email</button><a class="chip" href="mailto:?subject=${encodeURIComponent(n.follow_up_email.subject)}&body=${encodeURIComponent(n.follow_up_email.body)}">Open in Mail</a></div></div>
      <h2 class="sec">Open questions</h2>${list(n.open_questions, 'Nothing left open.')}
      <h2 class="sec">Risks and blockers</h2>${list(n.risks, 'None raised.')}
      ${n.key_facts.length ? `<h2 class="sec">Facts and figures</h2><dl class="facts">${n.key_facts.map(f => `<dt>${esc(f.label)}</dt><dd>${esc(f.value)}</dd>`).join('')}</dl>` : ''}
      ${n.quotes.length ? `<h2 class="sec">Worth quoting</h2>${n.quotes.map(q => `<blockquote><p>“${esc(q.quote)}”</p><footer>${esc(q.speaker)} ${timeLink(q.time)}</footer></blockquote>`).join('')}` : ''}
      ${n.participants.length ? `<h2 class="sec">People</h2><ul class="bul">${n.participants.map(p => `<li><strong>${esc(p.name)}</strong>${p.role ? ' — ' + esc(p.role) : ''}</li>`).join('')}</ul>` : ''}
      ${n.tone ? `<h2 class="sec">Tone</h2><p class="prose">${esc(n.tone)}</p>` : ''}
      ${m.bookmarks && m.bookmarks.length ? `<h2 class="sec">Moments you marked</h2><ul class="bul">${m.bookmarks.map(b => `<li>${timeLink(b.t)} ${esc(nearestLine(m, b.t, names))}</li>`).join('')}</ul>` : ''}`;
  }
  bindTimeLinks(body);
}

function nearestLine(m, t, names) {
  const segs = m.transcript || [];
  let best = null;
  for (const s of segs) { if (s.start <= t + 1) best = s; else break; }
  if (!best) return '';
  const who = best.speaker ? (names[best.speaker] || 'Speaker ' + best.speaker) + ': ' : '';
  return who + best.text.slice(0, 140) + (best.text.length > 140 ? '…' : '');
}

function bindTimeLinks(root) {
  $$('.tlink', root).forEach(b => b.onclick = () => playAt(+b.dataset.t));
}

function renderTranscript(m, body) {
  const names = speakerNames(m);
  const labels = [...new Set((m.transcript || []).map(s => s.speaker).filter(Boolean))];
  body.innerHTML = `
    <div class="row between tools">
      <input type="search" id="tSearch" placeholder="Search the transcript" aria-label="Search the transcript">
      <button class="chip" data-act="copyTranscript">Copy</button>
    </div>
    ${labels.length ? `<p class="hint">Tap a name to rename that speaker.</p>` : ''}
    <div class="transcript" id="tList">${(m.transcript || []).map((s, i) => `
      <div class="tline" data-t="${s.start}" data-i="${i}">
        <button class="tlink" data-t="${s.start}">${esc(clock(s.start))}</button>
        <div>${s.speaker ? `<button class="who" data-speaker="${esc(s.speaker)}">${esc(names[s.speaker] || 'Speaker ' + s.speaker)}</button>` : ''}<p>${esc(s.text)}</p></div>
      </div>`).join('')}</div>`;
  $('#tSearch').oninput = e => {
    const q = e.target.value.trim().toLowerCase();
    $$('.tline', body).forEach(l => { l.hidden = q && !l.textContent.toLowerCase().includes(q); });
  };
  $$('.who', body).forEach(b => b.onclick = () => renameSpeaker(m, b.dataset.speaker));
  bindTimeLinks(body);
}

function renameSpeaker(m, label) {
  const names = speakerNames(m);
  const current = names[label] || 'Speaker ' + label;
  const box = document.createElement('div');
  box.className = 'inline-edit';
  box.innerHTML = `<label class="field">Name for “${esc(current)}”<input type="text" value="${esc(current)}"></label>
    <label class="check"><input type="checkbox" checked> Also rename everyone shown as “${esc(current)}”</label>
    <div class="row"><button class="btn primary">Save</button><button class="btn ghost">Cancel</button></div>`;
  const list = $('#tList');
  list.parentNode.insertBefore(box, list);
  const input = $('input[type=text]', box);
  input.focus(); input.select();
  const [save, cancel] = $$('button', box);
  cancel.onclick = () => box.remove();
  save.onclick = async () => {
    const v = input.value.trim();
    if (!v) return;
    m.speakerNames = m.speakerNames || {};
    const all = $('input[type=checkbox]', box).checked;
    for (const l of new Set(m.transcript.map(s => s.speaker).filter(Boolean))) {
      if (l === label || (all && (names[l] || 'Speaker ' + l) === current)) m.speakerNames[l] = v;
    }
    await store.saveMeeting(m);
    box.remove();
    if ($('#tabBody') && m.notes) { currentTab = 'transcript'; renderTab(m); } else renderTranscript(m, $('#tabBody'));
  };
}

const SUGGESTIONS = ['What do I need to do, and by when?', 'Write a short update I can post to my team', 'What was left unresolved?', 'What were the main disagreements?', 'Draft an agenda for the next meeting'];

function renderAsk(m, body) {
  m.chat = m.chat || [];
  body.innerHTML = `
    <div class="chat" id="chat">${m.chat.map(c => `<div class="msg ${c.role}">${esc(c.text)}</div>`).join('') || `<p class="muted">Ask anything about this meeting, or have Claude draft something from it.</p>`}</div>
    <div class="sugs">${SUGGESTIONS.map(s => `<button class="chip" data-sug="${esc(s)}">${esc(s)}</button>`).join('')}</div>
    <form class="ask" id="askForm"><textarea id="askInput" rows="1" placeholder="Ask about this meeting…" aria-label="Your question"></textarea><button class="btn primary" id="askBtn">Ask</button></form>
    ${m.chat.length ? `<button class="link-btn" data-act="clearChat">Clear conversation</button>` : ''}`;
  const form = $('#askForm');
  const input = $('#askInput');
  input.oninput = () => { input.style.height = 'auto'; input.style.height = Math.min(160, input.scrollHeight) + 'px'; };
  $$('[data-sug]', body).forEach(b => b.onclick = () => { input.value = b.dataset.sug; if (form.requestSubmit) form.requestSubmit(); else form.dispatchEvent(new Event('submit', { cancelable: true })); });
  form.onsubmit = async e => {
    e.preventDefault();
    const q = input.value.trim();
    if (!q) return;
    input.value = '';
    m.chat.push({ role: 'user', text: q });
    const chat = $('#chat');
    if (m.chat.length === 1) chat.innerHTML = '';
    chat.insertAdjacentHTML('beforeend', `<div class="msg user">${esc(q)}</div><div class="msg assistant pending">Thinking…</div>`);
    const out = chat.lastElementChild;
    out.scrollIntoView({ block: 'nearest' });
    $('#askBtn').disabled = true;
    try {
      const text = await ask(m, settings, m.chat, t => { out.textContent = t; out.classList.remove('pending'); });
      out.textContent = text;
      out.classList.remove('pending');
      m.chat.push({ role: 'assistant', text });
      await store.saveMeeting(m);
    } catch (err) {
      m.chat.pop();
      out.textContent = err.message;
      out.classList.add('bad');
    }
    $('#askBtn').disabled = false;
  };
}

// ---------- export ----------
function toMarkdown(m) {
  const n = m.notes;
  const names = speakerNames(m);
  const L = [];
  L.push(`# ${n.title}`, '', `${fmtDate(m.createdAt)} · ${clock(m.duration)}${m.kind && m.kind !== 'General' ? ' · ' + m.kind : ''}`, '', `**${n.tldr}**`, '', n.summary, '');
  if (n.key_points.length) L.push('## Key points', ...n.key_points.map(p => `- ${p}`), '');
  if (n.decisions.length) L.push('## Decisions', ...n.decisions.map(d => `- **${d.decision}**${d.rationale ? ' — ' + d.rationale : ''}`), '');
  if (n.action_items.length) L.push('## Action items', ...n.action_items.map((a, i) => `- [${(m.actionsDone || {})[i] ? 'x' : ' '}] ${a.task} — ${a.owner || 'Unassigned'}${a.due && a.due !== 'Not set' ? ', due ' + a.due : ''}`), '');
  if (n.notes.length) { L.push('## Notes'); n.notes.forEach(s => L.push('', `### ${s.topic}${s.time >= 0 ? ` (${clock(s.time)})` : ''}`, ...s.points.map(p => `- ${p}`))); L.push(''); }
  if (n.open_questions.length) L.push('## Open questions', ...n.open_questions.map(p => `- ${p}`), '');
  if (n.risks.length) L.push('## Risks and blockers', ...n.risks.map(p => `- ${p}`), '');
  if (n.next_steps.length) L.push('## Next steps', ...n.next_steps.map(p => `- ${p}`), '');
  if (n.next_meeting) L.push(`Next meeting: ${n.next_meeting}`, '');
  if (n.key_facts.length) L.push('## Facts and figures', ...n.key_facts.map(f => `- ${f.label}: ${f.value}`), '');
  L.push('## Transcript', '', transcriptText(m, names));
  return L.join('\n');
}

function plainTranscript(m) {
  return `${(m.notes && m.notes.title) || m.title || 'Meeting'}\n${fmtDate(m.createdAt)}\n\n` + transcriptText(m, speakerNames(m));
}

async function handleAction(act, el) {
  if (act === 'settings') return openSettings();
  const art = el.closest('[data-id]') || $('.meeting');
  const id = art && art.dataset.id;
  const m = id ? await store.getMeeting(id) : null;
  if (!m) return;
  const title = safeName((m.notes && m.notes.title) || m.title);
  switch (act) {
    case 'process': processMeeting(id); renderMeeting(id, true); break;
    case 'reprocess': processMeeting(id); renderMeeting(id, true); break;   // old notes stay until new ones arrive
    case 'share': {
      const text = toMarkdown(m);
      if (navigator.share) {
        try { await navigator.share({ title: m.notes.title, text }); } catch (e) { if (e.name !== 'AbortError') copy(text, 'Copied the notes'); }
      } else copy(text, 'Copied the notes');
      break;
    }
    case 'copyMd': copy(toMarkdown(m), 'Copied the notes'); break;
    case 'dlMd': download(new Blob([toMarkdown(m)], { type: 'text/markdown' }), title + '.md'); break;
    case 'dlTxt': download(new Blob([plainTranscript(m)], { type: 'text/plain' }), title + ' transcript.txt'); break;
    case 'copyTranscript': copy(plainTranscript(m), 'Copied the transcript'); break;
    case 'copyEmail': copy(`${m.notes.follow_up_email.subject}\n\n${m.notes.follow_up_email.body}`, 'Copied the email'); break;
    case 'copyActions': {
      const done = m.actionsDone || {};
      copy(m.notes.action_items.map((a, i) => `${done[i] ? '☑' : '☐'} ${a.task} (${a.owner || 'Unassigned'}${a.due && a.due !== 'Not set' ? ', ' + a.due : ''})`).join('\n'), 'Copied the checklist');
      break;
    }
    case 'clearChat': m.chat = []; await store.saveMeeting(m); renderTab(m); break;
    case 'dlAudio': {
      const segs = await store.getSegments(id);
      const ext = t => (/mp4|m4a|aac/.test(t) ? 'm4a' : /wav/.test(t) ? 'wav' : /mpeg/.test(t) ? 'mp3' : /ogg/.test(t) ? 'ogg' : 'webm');
      const files = segs.map((s, i) => new File([s.blob], `${title}${segs.length > 1 ? ' part ' + (i + 1) : ''}.${ext(s.blob.type)}`, { type: s.blob.type }));
      if (navigator.canShare && files.length && navigator.canShare({ files })) {
        try { await navigator.share({ files, title }); break; } catch (e) { if (e.name === 'AbortError') break; }
      }
      files.forEach((f, i) => setTimeout(() => download(f, f.name), i * 600));
      break;
    }
    case 'delete': {
      if (el.dataset.confirm !== '1') { el.dataset.confirm = '1'; el.textContent = 'Tap again to delete'; setTimeout(() => { el.dataset.confirm = ''; el.textContent = 'Delete'; }, 4000); break; }
      if (player) { player.destroy(); player = null; }
      await store.deleteMeeting(id);
      toast('Meeting deleted');
      location.hash = 'home';
      break;
    }
  }
}

document.addEventListener('click', e => {
  const el = e.target.closest('[data-act]');
  if (el) { e.preventDefault(); handleAction(el.dataset.act, el); }
});

// ---------- settings ----------
const dlg = $('#settings');
const form = $('#settingsForm');
function fillSelect(sel, items, value) {
  sel.innerHTML = items.map(i => `<option value="${esc(i.id)}">${esc(i.label)}</option>`).join('');
  sel.value = value;
}
async function openSettings() {
  fillSelect($('#claudeModel'), CLAUDE_MODELS, settings.claudeModel);
  fillSelect($('#openaiModel'), STT_MODELS.openai, settings.openaiModel);
  fillSelect($('#groqModel'), STT_MODELS.groq, settings.groqModel);
  for (const el of form.elements) {
    if (!el.name || !(el.name in settings)) continue;
    if (el.type === 'checkbox') el.checked = !!settings[el.name];
    else if (el.type === 'radio') el.checked = settings[el.name] === el.value;
    else el.value = settings[el.name];
  }
  showSttBlock();
  const est = await store.storageEstimate();
  const all = await store.listMeetings();
  $('#storageLine').textContent = `${all.length} meeting${all.length === 1 ? '' : 's'} saved${est ? ` · ${bytes(est.usage)} used of about ${bytes(est.quota)} available` : ''}.`;
  dlg.showModal();
}
function showSttBlock() {
  const v = (form.querySelector('[name=sttProvider]:checked') || {}).value || 'openai';
  $$('[data-stt]', form).forEach(d => { d.hidden = d.dataset.stt !== v; });
}
form.addEventListener('change', e => { if (e.target.name === 'sttProvider') showSttBlock(); });
$('#openSettings').onclick = openSettings;
$('#closeSettings').onclick = () => dlg.close('close');
dlg.addEventListener('close', () => {
  if (dlg.returnValue !== 'save') return;
  const next = { ...settings };
  for (const el of form.elements) {
    if (!el.name || !(el.name in next)) continue;
    if (el.type === 'checkbox') next[el.name] = el.checked;
    else if (el.type === 'radio') { if (el.checked) next[el.name] = el.value; }
    else next[el.name] = el.value.trim();
  }
  settings = next;
  store.saveSettings(settings);
  toast('Settings saved');
  if (!location.hash || location.hash === '#home') renderHome();
});

// ---------- start-up ----------
async function recover() {
  const all = await store.listMeetings();
  for (const m of all) {
    if (m.status === 'recording') {               // the app closed mid-recording: keep what was saved
      m.status = 'recorded';
      m.recovered = true;
      await store.saveMeeting(m);
    } else if ((m.status === 'transcribing' || m.status === 'summarizing') && settings.autoProcess) {
      processMeeting(m.id);                        // interrupted while processing: carry on
    }
  }
}

window.addEventListener('beforeunload', e => { if (rec) { e.preventDefault(); e.returnValue = ''; } });

if ('serviceWorker' in navigator && location.protocol === 'https:') {
  navigator.serviceWorker.register('sw.js').catch(() => {});
}

recover().finally(route);
