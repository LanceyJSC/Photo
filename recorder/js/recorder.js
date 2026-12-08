// Meeting recorder.
// - Records the microphone with MediaRecorder (Opus/WebM on Android and desktop, AAC/MP4 on iPhone).
// - Starts a fresh file every SEGMENT_SECONDS so no piece is too large for the transcription
//   services (25 MB limit) and so a long meeting never has to be decoded in one go on the phone.
//   The next file starts a moment before the previous one stops, so nothing is lost between them.
// - Saves audio to IndexedDB every few seconds (crash-safe).
// - Keeps the screen awake while recording (a locked phone stops web recording).
// - Optionally shows rough live captions with the browser's own speech recognition.

import { putChunk } from './store.js';

// Overridable only so the automated test can exercise file rotation quickly.
export const SEGMENT_SECONDS = (typeof window !== 'undefined' && window.MINUTES_SEGMENT_SECONDS) || 10 * 60;
const TIMESLICE_MS = 4000;

export function pickMimeType() {
  if (typeof MediaRecorder === 'undefined') return '';
  const prefs = ['audio/webm;codecs=opus', 'audio/mp4;codecs=mp4a.40.2', 'audio/mp4', 'audio/webm', 'audio/ogg;codecs=opus'];
  for (const t of prefs) {
    try { if (MediaRecorder.isTypeSupported(t)) return t; } catch (e) { /* ignore */ }
  }
  return '';
}

export function recordingSupported() {
  return !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia && typeof MediaRecorder !== 'undefined');
}

export function speechRecognitionAvailable() {
  return !!(window.SpeechRecognition || window.webkitSpeechRecognition);
}

export class MeetingRecorder {
  constructor(meetingId, { onLevel, onTick, onCaption, onWarning, liveCaptions, language } = {}) {
    this.meetingId = meetingId;
    this.onLevel = onLevel || (() => {});
    this.onTick = onTick || (() => {});
    this.onCaption = onCaption || (() => {});
    this.onWarning = onWarning || (() => {});
    this.wantCaptions = !!liveCaptions;
    this.language = language || '';
    this.state = 'idle';            // idle | recording | paused | stopped
    this.seg = 0;
    this.segments = [];             // [{seg, start, duration}]
    this.captions = [];             // [{t, text}] final phrases with their time
    this.mime = pickMimeType();
    this.pending = new Set();       // in-flight chunk writes
  }

  // Elapsed recorded seconds (pauses excluded).
  elapsed() {
    if (this.state === 'recording') return this.accum + (performance.now() - this.runStart) / 1000;
    return this.accum || 0;
  }

  async start() {
    this.stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 },
    });
    this.accum = 0;
    this.runStart = performance.now();
    this.state = 'recording';
    this._startSegment();
    this._meter();
    this._wake();
    if (this.wantCaptions) this._startCaptions();
    this.timer = setInterval(() => this._tick(), 250);
    this._onVis = () => {
      if (document.visibilityState === 'visible') {
        this._wake();
        if (this.ctx && this.ctx.state === 'suspended') this.ctx.resume().catch(() => {});
      } else if (this.state === 'recording') {
        this.hiddenAt = this.elapsed();
      }
      if (document.visibilityState === 'visible' && this.hiddenAt != null) {
        this.onWarning('The app was in the background. Some phones pause the microphone then: check the level meter is moving.');
        this.hiddenAt = null;
      }
    };
    document.addEventListener('visibilitychange', this._onVis);
    this.stream.getAudioTracks().forEach(t => {
      t.onended = () => { if (this.state !== 'stopped') this.onWarning('The microphone was taken by another app or a call. Recording stopped at this point.'); };
    });
  }

  _newMediaRecorder() {
    const opts = { audioBitsPerSecond: 64000 };
    if (this.mime) opts.mimeType = this.mime;
    try { return new MediaRecorder(this.stream, opts); } catch (e) { return new MediaRecorder(this.stream); }
  }

  _startSegment() {
    const seg = this.seg;
    const rec = this._newMediaRecorder();
    let idx = 0;
    const segInfo = { seg, start: this.elapsed(), duration: 0 };
    this.segments.push(segInfo);
    rec.ondataavailable = e => {
      if (!e.data || !e.data.size) return;
      const p = putChunk(this.meetingId, seg, idx++, e.data).catch(err => this.onWarning('Could not save audio: ' + err.message));
      this.pending.add(p);
      p.finally(() => this.pending.delete(p));
    };
    rec.onerror = e => this.onWarning('Recorder error: ' + ((e.error && e.error.message) || 'unknown'));
    rec.start(TIMESLICE_MS);
    this.rec = rec;
    this.segInfo = segInfo;
    this.segStartedAt = this.elapsed();
  }

  // Start the next file, then stop the old one (a few ms overlap, no gap).
  _rotate() {
    const old = this.rec;
    const oldInfo = this.segInfo;
    oldInfo.duration = this.elapsed() - oldInfo.start;
    this.seg += 1;
    this._startSegment();
    try { old.stop(); } catch (e) { /* already stopped */ }
  }

  _tick() {
    if (this.state !== 'recording') return;
    const t = this.elapsed();
    if (t - this.segStartedAt >= SEGMENT_SECONDS) this._rotate();
    this.onTick(t);
  }

  pause() {
    if (this.state !== 'recording') return;
    this.accum = this.elapsed();
    this.state = 'paused';
    try { this.rec.pause(); } catch (e) { /* older Safari */ }
    if (this.recog) { try { this.recog.stop(); } catch (e) { /* ignore */ } }
  }

  resume() {
    if (this.state !== 'paused') return;
    this.runStart = performance.now();
    this.state = 'recording';
    try { this.rec.resume(); } catch (e) { /* older Safari */ }
    if (this.wantCaptions) this._startCaptions();
    this._wake();
  }

  async stop() {
    if (this.state === 'stopped' || this.state === 'idle') return this.result();
    const total = this.elapsed();
    this.accum = total;
    this.state = 'stopped';
    clearInterval(this.timer);
    this.segInfo.duration = total - this.segInfo.start;
    await new Promise(resolve => {
      const rec = this.rec;
      if (rec.state === 'inactive') return resolve();
      rec.addEventListener('stop', () => setTimeout(resolve, 0), { once: true });
      try { rec.stop(); } catch (e) { resolve(); }
    });
    await Promise.allSettled([...this.pending]);
    if (this.recog) { try { this.recog.stop(); } catch (e) { /* ignore */ } }
    this.stream.getTracks().forEach(t => t.stop());
    if (this.ctx) this.ctx.close().catch(() => {});
    cancelAnimationFrame(this.raf);
    if (this.lock) { this.lock.release().catch(() => {}); this.lock = null; }
    document.removeEventListener('visibilitychange', this._onVis);
    return this.result();
  }

  result() {
    return { duration: this.accum || 0, segments: this.segments.map(s => ({ ...s })), captions: this.captions.slice(), mime: this.mime };
  }

  _meter() {
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      this.ctx = new AC();
      const src = this.ctx.createMediaStreamSource(this.stream);
      const an = this.ctx.createAnalyser();
      an.fftSize = 1024;
      src.connect(an);
      const buf = new Float32Array(an.fftSize);
      const loop = () => {
        an.getFloatTimeDomainData(buf);
        let sum = 0;
        for (let i = 0; i < buf.length; i++) sum += buf[i] * buf[i];
        const rms = Math.sqrt(sum / buf.length);
        this.onLevel(this.state === 'recording' ? Math.min(1, rms * 6) : 0);
        this.raf = requestAnimationFrame(loop);
      };
      loop();
    } catch (e) { /* meter is optional */ }
  }

  async _wake() {
    try {
      if ('wakeLock' in navigator && !this.lock && this.state === 'recording') {
        this.lock = await navigator.wakeLock.request('screen');
        this.lock.addEventListener('release', () => { this.lock = null; });
      }
    } catch (e) { /* not allowed: user must keep the screen on */ }
  }

  _startCaptions() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return;
    const r = new SR();
    r.continuous = true;
    r.interimResults = true;
    if (this.language) r.lang = this.language;
    r.onresult = ev => {
      let interim = '';
      for (let i = ev.resultIndex; i < ev.results.length; i++) {
        const res = ev.results[i];
        if (res.isFinal) {
          const text = res[0].transcript.trim();
          if (text) this.captions.push({ t: Math.max(0, this.elapsed() - 3), text });
        } else {
          interim += res[0].transcript;
        }
      }
      this.onCaption(this.captions, interim);
    };
    r.onerror = e => {
      if (e.error === 'not-allowed' || e.error === 'service-not-allowed') { this.wantCaptions = false; }
    };
    // Browsers end recognition after silence or ~60 s: restart while recording.
    r.onend = () => {
      if (this.state === 'recording' && this.wantCaptions && this.recog === r) {
        setTimeout(() => { if (this.state === 'recording' && this.recog === r) { try { r.start(); } catch (e) { /* ignore */ } } }, 250);
      }
    };
    this.recog = r;
    try { r.start(); } catch (e) { /* ignore */ }
  }
}
