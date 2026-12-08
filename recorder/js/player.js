// Plays a meeting recorded as several files as if it were one: one timeline, seeking across files.

export class SegmentPlayer {
  constructor(segments, onTime, onState) {
    // segments: [{blob, start, duration}]
    this.segs = segments.map(s => ({ ...s, url: URL.createObjectURL(s.blob) }));
    this.audio = new Audio();
    this.audio.preload = 'auto';
    this.i = -1;
    this.rate = 1;
    this.onTime = onTime || (() => {});
    this.onState = onState || (() => {});
    this.audio.addEventListener('timeupdate', () => this.onTime(this.time()));
    this.audio.addEventListener('play', () => this.onState(true));
    this.audio.addEventListener('pause', () => this.onState(false));
    this.audio.addEventListener('ended', () => {
      if (this.i + 1 < this.segs.length) { this._load(this.i + 1, 0, true); } else { this.onState(false); }
    });
    if (this.segs.length) this._load(0, 0, false);
  }

  get total() {
    const last = this.segs[this.segs.length - 1];
    return last ? last.start + (last.duration || 0) : 0;
  }

  time() {
    const s = this.segs[this.i];
    return s ? s.start + (this.audio.currentTime || 0) : 0;
  }

  _load(i, offset, play) {
    if (i !== this.i) {
      this.i = i;
      this.audio.src = this.segs[i].url;
    }
    const go = () => {
      try { this.audio.currentTime = Math.max(0, offset); } catch (e) { /* not seekable yet */ }
      this.audio.playbackRate = this.rate;
      if (play) this.audio.play().catch(() => this.onState(false));
    };
    if (this.audio.readyState >= 1) go(); else this.audio.addEventListener('loadedmetadata', go, { once: true });
  }

  seek(t, play = false) {
    if (!this.segs.length) return;
    let i = this.segs.length - 1;
    for (let k = 0; k < this.segs.length; k++) {
      const s = this.segs[k];
      if (t < s.start + (s.duration || Infinity)) { i = k; break; }
    }
    this._load(i, t - this.segs[i].start, play);
  }

  toggle() {
    if (this.audio.paused) this.audio.play().catch(() => {}); else this.audio.pause();
  }

  skip(d) { this.seek(Math.max(0, Math.min(this.total, this.time() + d)), !this.audio.paused); }

  setRate(r) { this.rate = r; this.audio.playbackRate = r; }

  destroy() {
    this.audio.pause();
    this.audio.removeAttribute('src');
    this.segs.forEach(s => URL.revokeObjectURL(s.url));
  }
}
