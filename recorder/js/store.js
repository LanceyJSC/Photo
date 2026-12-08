// Local storage for meetings: IndexedDB keeps the audio and the results on the phone.
// Stores: "meetings" (one record per meeting) and "chunks" (audio pieces, written every few
// seconds while recording so a crash or a closed tab loses almost nothing).

const DB_NAME = 'minutes';
const DB_VERSION = 1;
let dbPromise = null;

function open() {
  if (dbPromise) return dbPromise;
  dbPromise = new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains('meetings')) {
        db.createObjectStore('meetings', { keyPath: 'id' });
      }
      if (!db.objectStoreNames.contains('chunks')) {
        const s = db.createObjectStore('chunks', { keyPath: ['meetingId', 'seg', 'idx'] });
        s.createIndex('byMeeting', 'meetingId');
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
  return dbPromise;
}

function tx(store, mode, fn) {
  return open().then(db => new Promise((resolve, reject) => {
    const t = db.transaction(store, mode);
    const s = t.objectStore(store);
    let out;
    Promise.resolve(fn(s)).then(v => { out = v; });
    t.oncomplete = () => resolve(out);
    t.onerror = () => reject(t.error);
    t.onabort = () => reject(t.error || new Error('Storage transaction aborted'));
  }));
}

function reqP(r) {
  return new Promise((resolve, reject) => {
    r.onsuccess = () => resolve(r.result);
    r.onerror = () => reject(r.error);
  });
}

export function newId() {
  return Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
}

export async function saveMeeting(m) {
  m.updatedAt = Date.now();
  await tx('meetings', 'readwrite', s => s.put(m));
  return m;
}

export async function getMeeting(id) {
  return tx('meetings', 'readonly', s => reqP(s.get(id)));
}

export async function listMeetings() {
  const all = await tx('meetings', 'readonly', s => reqP(s.getAll()));
  return (all || []).sort((a, b) => b.createdAt - a.createdAt);
}

export async function deleteMeeting(id) {
  await tx('chunks', 'readwrite', async s => {
    const keys = await reqP(s.index('byMeeting').getAllKeys(id));
    for (const k of keys) s.delete(k);
  });
  await tx('meetings', 'readwrite', s => s.delete(id));
}

export async function putChunk(meetingId, seg, idx, blob) {
  await tx('chunks', 'readwrite', s => s.put({ meetingId, seg, idx, blob }));
}

// Returns [{seg, blob}] with each segment's pieces joined in order.
export async function getSegments(meetingId) {
  const rows = await tx('chunks', 'readonly', s => reqP(s.index('byMeeting').getAll(meetingId)));
  const bySeg = new Map();
  for (const r of rows || []) {
    if (!bySeg.has(r.seg)) bySeg.set(r.seg, []);
    bySeg.get(r.seg).push(r);
  }
  return [...bySeg.entries()]
    .sort((a, b) => a[0] - b[0])
    .map(([seg, parts]) => {
      parts.sort((a, b) => a.idx - b.idx);
      const type = parts.find(p => p.blob && p.blob.type)?.blob.type || 'audio/webm';
      return { seg, blob: new Blob(parts.map(p => p.blob), { type }) };
    })
    .filter(s => s.blob.size > 0);
}

export async function storageEstimate() {
  try {
    if (navigator.storage && navigator.storage.estimate) return await navigator.storage.estimate();
  } catch (e) { /* not available */ }
  return null;
}

export async function askPersistent() {
  try {
    if (navigator.storage && navigator.storage.persist) return await navigator.storage.persist();
  } catch (e) { /* not available */ }
  return false;
}

// Settings live in localStorage (small, device-only).
const SETTINGS_KEY = 'minutes.settings.v1';
export const DEFAULT_SETTINGS = {
  anthropicKey: '',
  claudeModel: 'claude-opus-5-5',
  sttProvider: 'openai',          // openai | groq | browser
  openaiKey: '',
  openaiModel: 'gpt-4o-transcribe-diarize',
  groqKey: '',
  groqModel: 'whisper-large-v3',
  language: '',                   // '' = detect automatically
  liveCaptions: true,
  autoProcess: true,
  myName: '',
};

export function loadSettings() {
  try {
    const raw = localStorage.getItem(SETTINGS_KEY);
    return { ...DEFAULT_SETTINGS, ...(raw ? JSON.parse(raw) : {}) };
  } catch (e) {
    return { ...DEFAULT_SETTINGS };
  }
}

export function saveSettings(s) {
  try { localStorage.setItem(SETTINGS_KEY, JSON.stringify(s)); } catch (e) { /* private mode */ }
}
