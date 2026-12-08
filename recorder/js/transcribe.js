// Speech-to-text. Audio goes straight from the phone to the chosen service with the user's key.
//   openai: gpt-4o-transcribe-diarize (who said what), whisper-1 (timestamps), gpt-4o-transcribe
//   groq:   whisper-large-v3 / whisper-large-v3-turbo (fast, cheap, timestamps)
//   browser: no upload; uses the live captions captured while recording.
// Each request is kept under the services' 25 MB / ~20 minute limits: recordings are already
// cut into 10-minute files; a large imported file is decoded and cut into 16 kHz WAV pieces.

const MAX_BYTES = 24 * 1024 * 1024;
const MAX_SECONDS = 20 * 60;
const PIECE_SECONDS = 10 * 60;

export const STT_MODELS = {
  openai: [
    { id: 'gpt-4o-transcribe-diarize', label: 'GPT-4o + speaker labels (best)' },
    { id: 'whisper-1', label: 'Whisper (timestamps, no speakers)' },
    { id: 'gpt-4o-transcribe', label: 'GPT-4o Transcribe (text only)' },
  ],
  groq: [
    { id: 'whisper-large-v3', label: 'Whisper large v3 (most accurate)' },
    { id: 'whisper-large-v3-turbo', label: 'Whisper large v3 turbo (fastest)' },
  ],
};

function extFor(type) {
  if (/mp4|m4a|aac/.test(type)) return 'm4a';
  if (/ogg/.test(type)) return 'ogg';
  if (/wav/.test(type)) return 'wav';
  if (/mpeg|mp3/.test(type)) return 'mp3';
  return 'webm';
}

function mediaDuration(blob) {
  return new Promise(resolve => {
    const a = document.createElement('audio');
    const url = URL.createObjectURL(blob);
    let done = false;
    const finish = d => { if (done) return; done = true; URL.revokeObjectURL(url); resolve(d); };
    a.preload = 'metadata';
    a.onloadedmetadata = () => {
      if (a.duration === Infinity) {            // WebM from MediaRecorder: seek to the end to learn it
        a.currentTime = 1e7;
        a.ontimeupdate = () => { a.ontimeupdate = null; finish(isFinite(a.duration) ? a.duration : 0); };
      } else finish(isFinite(a.duration) ? a.duration : 0);
    };
    a.onerror = () => finish(0);
    setTimeout(() => finish(0), 8000);
    a.src = url;
  });
}
export { mediaDuration };

function wavFromFloat(samples, rate) {
  const buf = new ArrayBuffer(44 + samples.length * 2);
  const v = new DataView(buf);
  const w = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  w(0, 'RIFF'); v.setUint32(4, 36 + samples.length * 2, true); w(8, 'WAVE');
  w(12, 'fmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, rate, true); v.setUint32(28, rate * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true);
  w(36, 'data'); v.setUint32(40, samples.length * 2, true);
  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    v.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return new Blob([buf], { type: 'audio/wav' });
}

// Decode a whole file at 16 kHz mono and cut it into WAV pieces.
async function splitToWav(blob, onStatus) {
  onStatus && onStatus('Preparing a long audio file…');
  const OAC = window.OfflineAudioContext || window.webkitOfflineAudioContext;
  const ctx = new OAC(1, 16000, 16000);
  let audio;
  try {
    audio = await ctx.decodeAudioData(await blob.arrayBuffer());
  } catch (e) {
    throw new Error('This phone could not decode the file to split it. Try a shorter file, or record it in the app (recordings are split automatically).');
  }
  const rate = audio.sampleRate;
  const n = audio.length;
  const mono = new Float32Array(n);
  for (let c = 0; c < audio.numberOfChannels; c++) {
    const d = audio.getChannelData(c);
    for (let i = 0; i < n; i++) mono[i] += d[i] / audio.numberOfChannels;
  }
  const pieces = [];
  const step = PIECE_SECONDS * rate;
  for (let s = 0; s < n; s += step) {
    const part = mono.subarray(s, Math.min(n, s + step));
    pieces.push({ blob: wavFromFloat(part, rate), offset: s / rate, duration: part.length / rate });
  }
  return pieces;
}

// Turn a meeting's audio segments into upload-sized pieces with time offsets.
export async function planPieces(segments, onStatus) {
  const out = [];
  for (const s of segments) {
    const dur = s.duration || await mediaDuration(s.blob);
    if (s.blob.size <= MAX_BYTES && (!dur || dur <= MAX_SECONDS)) {
      out.push({ blob: s.blob, offset: s.start || 0, duration: dur });
    } else {
      const parts = await splitToWav(s.blob, onStatus);
      for (const p of parts) out.push({ blob: p.blob, offset: (s.start || 0) + p.offset, duration: p.duration });
    }
  }
  return out;
}

async function postWithRetry(url, key, form) {
  let lastErr;
  for (let attempt = 0; attempt < 4; attempt++) {
    let res;
    try {
      res = await fetch(url, { method: 'POST', headers: { Authorization: 'Bearer ' + key }, body: form() });
    } catch (e) {
      lastErr = new Error('Network error while uploading audio. Check the connection and try again.');
      await new Promise(r => setTimeout(r, 1500 * (attempt + 1)));
      continue;
    }
    if (res.ok) return res.json();
    let msg = '';
    try { const j = await res.json(); msg = (j.error && (j.error.message || j.error)) || ''; } catch (e) { /* not json */ }
    if (res.status === 401) throw new Error('The transcription key was rejected (401). Check it in Settings.');
    if (res.status === 413) throw new Error('A piece of audio was too large for the service (413).');
    lastErr = new Error(`Transcription failed (${res.status}) ${msg}`.trim());
    if (res.status !== 429 && res.status < 500) throw lastErr;
    const wait = Number(res.headers.get('retry-after')) * 1000 || 2000 * (attempt + 1);
    await new Promise(r => setTimeout(r, Math.min(wait, 20000)));
  }
  throw lastErr;
}

async function transcribePiece(piece, pieceIndex, pieceCount, settings) {
  const provider = settings.sttProvider;
  const isGroq = provider === 'groq';
  const url = isGroq ? 'https://api.groq.com/openai/v1/audio/transcriptions' : 'https://api.openai.com/v1/audio/transcriptions';
  const key = isGroq ? settings.groqKey : settings.openaiKey;
  const model = isGroq ? settings.groqModel : settings.openaiModel;
  if (!key) throw new Error(`Add your ${isGroq ? 'Groq' : 'OpenAI'} key in Settings to transcribe.`);

  const diarize = /diarize/.test(model);
  const verbose = /whisper/.test(model);
  const form = () => {
    const f = new FormData();
    f.append('file', piece.blob, `meeting-part-${pieceIndex + 1}.${extFor(piece.blob.type)}`);
    f.append('model', model);
    if (settings.language) f.append('language', settings.language.slice(0, 2));
    if (diarize) {
      f.append('response_format', 'diarized_json');
      f.append('chunking_strategy', 'auto');
    } else if (verbose) {
      f.append('response_format', 'verbose_json');
      f.append('timestamp_granularities[]', 'segment');
    } else {
      f.append('response_format', 'json');
    }
    return f;
  };
  const j = await postWithRetry(url, key, form);
  const off = piece.offset || 0;
  // Speaker labels restart in every piece, so they are tagged with the piece number;
  // Claude later matches them up into the same people across the whole meeting.
  const tag = l => (pieceCount > 1 ? `${pieceIndex + 1}${l}` : `${l}`);
  if (Array.isArray(j.segments) && j.segments.length) {
    return j.segments
      .map(s => ({
        start: off + (Number(s.start) || 0),
        end: off + (Number(s.end) || Number(s.start) || 0),
        speaker: s.speaker != null ? tag(String(s.speaker)) : '',
        text: String(s.text || '').trim(),
      }))
      .filter(s => s.text);
  }
  const text = String(j.text || '').trim();
  return text ? [{ start: off, end: off + (piece.duration || 0), speaker: '', text }] : [];
}

export async function transcribe(segments, settings, onProgress) {
  const pieces = await planPieces(segments, msg => onProgress && onProgress({ message: msg }));
  const all = [];
  for (let i = 0; i < pieces.length; i++) {
    onProgress && onProgress({ message: pieces.length > 1 ? `Transcribing part ${i + 1} of ${pieces.length}…` : 'Transcribing…', done: i, total: pieces.length });
    const segs = await transcribePiece(pieces[i], i, pieces.length, settings);
    all.push(...segs);
  }
  return mergeShort(all);
}

// Captions from the browser's own recogniser (free; rough; no speakers).
export function captionsToTranscript(captions, duration) {
  const out = captions.map((c, i) => ({
    start: c.t,
    end: i + 1 < captions.length ? captions[i + 1].t : duration || c.t,
    speaker: '',
    text: c.text,
  }));
  return mergeShort(out);
}

// Join consecutive fragments from the same speaker into readable paragraphs.
function mergeShort(segs) {
  const out = [];
  for (const s of segs) {
    const last = out[out.length - 1];
    if (last && last.speaker === s.speaker && s.start - last.end < 2.5 && last.text.length + s.text.length < 400) {
      last.text += ' ' + s.text;
      last.end = s.end;
    } else {
      out.push({ ...s });
    }
  }
  return out;
}
