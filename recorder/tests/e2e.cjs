// End-to-end check of Minutes in Chromium with a fake microphone and mocked OpenAI + Claude APIs.
// Run from the repository root:  node recorder/tests/e2e.cjs
// (needs Playwright with Chromium; starts its own static server on a free port)

const { chromium } = require('playwright');
const http = require('http');
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const OUT = process.env.SHOTS || path.join(require('os').tmpdir(), 'minutes-shots');
fs.mkdirSync(OUT, { recursive: true });
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.webmanifest': 'application/manifest+json' };

function serve() {
  return new Promise(resolve => {
    const srv = http.createServer((req, res) => {
      let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
      if (p.endsWith('/')) p += 'index.html';
      const f = path.join(ROOT, p);
      if (!f.startsWith(ROOT) || !fs.existsSync(f)) { res.writeHead(404); return res.end(); }
      res.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' });
      fs.createReadStream(f).pipe(res);
    }).listen(0, () => resolve(srv));
  });
}

const NOTES = {
  title: 'Launch date and budget review', tldr: 'The team agreed to launch on 3 March and keep the budget at £40k.',
  summary: 'The team reviewed the launch plan.\n\nThey agreed the date and budget.', meeting_type: 'Team meeting',
  tone: 'Constructive and quick.', speakers: [{ label: '1A', name: 'Priya' }, { label: '2A', name: 'Priya' }, { label: '1B', name: 'Tom' }],
  participants: [{ name: 'Priya', role: 'PM' }, { name: 'Tom', role: 'Client' }],
  key_points: ['Launch is 3 March', 'Budget stays at £40k'],
  decisions: [{ decision: 'Launch on 3 March', rationale: 'Marketing is ready', time: 2 }],
  action_items: [{ task: 'Send the revised plan to Tom', owner: 'Priya', due: 'Friday', priority: 'high', time: 3 },
    { task: 'Book the launch venue', owner: 'Unassigned', due: 'Not set', priority: 'medium', time: -1 }],
  notes: [{ topic: 'Launch date', time: 1, points: ['3 March agreed'] }],
  open_questions: ['Who signs off the press release?'], risks: ['Venue availability'],
  key_facts: [{ label: 'Budget', value: '£40k' }], quotes: [{ speaker: 'Tom', quote: 'Let us do it.', time: 4 }],
  next_steps: ['Priya circulates the plan'], next_meeting: 'Next Tuesday',
  follow_up_email: { subject: 'Recap: launch review', body: 'Hi all,\n\nThanks for today.' },
};

function sse(text) {
  const ev = (type, data) => `event: ${type}\ndata: ${JSON.stringify({ type, ...data })}\n\n`;
  const msg = { id: 'msg_test', type: 'message', role: 'assistant', model: 'claude-opus-5-5', content: [], stop_reason: null, stop_sequence: null, usage: { input_tokens: 10, output_tokens: 1 } };
  let out = ev('message_start', { message: msg });
  out += ev('content_block_start', { index: 0, content_block: { type: 'text', text: '' } });
  for (let i = 0; i < text.length; i += 400) out += ev('content_block_delta', { index: 0, delta: { type: 'text_delta', text: text.slice(i, i + 400) } });
  out += ev('content_block_stop', { index: 0 });
  out += ev('message_delta', { delta: { stop_reason: 'end_turn', stop_sequence: null }, usage: { output_tokens: 50 } });
  out += ev('message_stop', {});
  return out;
}

(async () => {
  const srv = await serve();
  const base = `http://localhost:${srv.address().port}/`;
  const browser = await chromium.launch({ args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, permissions: ['microphone'] });
  await ctx.addInitScript(() => {
    window.MINUTES_SEGMENT_SECONDS = 4;   // rotate files every 4 s so the test covers multi-file meetings
    if (!localStorage.getItem('minutes.settings.v1')) {
      localStorage.setItem('minutes.settings.v1', JSON.stringify({ anthropicKey: 'sk-ant-test', openaiKey: 'sk-test', myName: 'Sam', liveCaptions: false }));
    }
  });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });

  const sttCalls = [];
  const claudeCalls = [];
  await page.route('https://api.openai.com/**', async route => {
    const req = route.request();
    const body = req.postDataBuffer() || Buffer.alloc(0);
    const n = sttCalls.length;
    sttCalls.push({ auth: req.headers()['authorization'], size: body.length, model: /name="model"\r\n\r\n([^\r]+)/.exec(body.toString('latin1'))?.[1], fmt: /name="response_format"\r\n\r\n([^\r]+)/.exec(body.toString('latin1'))?.[1] });
    await route.fulfill({ contentType: 'application/json', body: JSON.stringify({ text: 'x', segments: [
      { speaker: 'A', start: 0.2, end: 1.5, text: n === 0 ? 'Shall we launch on the third of March?' : 'Part ' + (n + 1) + ' from A.' },
      { speaker: 'B', start: 1.8, end: 3.0, text: 'Yes, let us do it.' },
    ] }) });
  });
  await page.route('https://api.anthropic.com/**', async route => {
    const req = route.request();
    const body = JSON.parse(req.postData());
    claudeCalls.push({ headers: req.headers(), body });
    const isNotes = !!(body.output_config && body.output_config.format);
    await route.fulfill({ status: 200, headers: { 'content-type': 'text/event-stream' }, body: sse(isNotes ? JSON.stringify(NOTES) : 'Priya must send the revised plan to Tom by Friday [0:03].') });
  });

  const check = (cond, msg) => { if (!cond) { throw new Error('FAILED: ' + msg); } console.log('ok -', msg); };

  await page.goto(base + '#home');
  await page.waitForSelector('#goRecord');
  await page.screenshot({ path: path.join(OUT, '1-home.png') });
  check(!(await page.$('.notice:not(.warn)')), 'no setup notice when keys are present');

  await page.click('#goRecord');
  await page.fill('#mTitle', 'Launch review');
  await page.fill('#mAttendees', 'Priya (PM), Tom (client)');
  await page.screenshot({ path: path.join(OUT, '2-prep.png') });
  await page.click('#startRec');
  await page.waitForSelector('#stopBtn');
  await page.waitForTimeout(2500);
  await page.click('#markBtn');
  await page.waitForTimeout(7000);
  await page.screenshot({ path: path.join(OUT, '3-recording.png') });
  const shown = await page.textContent('#recTime');
  check(/^0:(0[89]|1\d)$/.test(shown.trim()), 'timer runs (' + shown.trim() + ')');
  await page.click('#stopBtn');

  await page.waitForSelector('.tabs', { timeout: 30000 });
  await page.screenshot({ path: path.join(OUT, '4-summary.png'), fullPage: true });
  check(sttCalls.length >= 3, `audio sent as ${sttCalls.length} separate files (rotation works)`);
  check(sttCalls.every(c => c.auth === 'Bearer sk-test' && c.model === 'gpt-4o-transcribe-diarize' && c.fmt === 'diarized_json'), 'OpenAI called with key, diarize model and format');
  check(sttCalls.every(c => c.size > 1000), 'every uploaded file has audio in it');
  const notesCall = claudeCalls[0];
  check(notesCall.body.model === 'claude-opus-5-5', 'notes use claude-opus-5-5');
  check(notesCall.body.fallbacks === 'default' && /server-side-fallback-2026-07-01/.test(notesCall.headers['anthropic-beta'] || ''), 'refusal fallback enabled');
  check(notesCall.body.output_config.format.type === 'json_schema', 'structured output schema sent');
  check(notesCall.headers['authorization'] === 'Bearer sk-ant-test' && notesCall.headers['anthropic-dangerous-direct-browser-access'] === 'true', 'Claude key sent from the browser');
  const userMsg = notesCall.body.messages[0].content;
  check(/Speaker 1A: Shall we launch/.test(userMsg) && /Speaker 2A: Part 2/.test(userMsg), 'transcript lines carry per-part speaker labels');
  check(/Moments the recorder flagged as important: 0:0[234]/.test(userMsg), 'bookmark passed to Claude');
  check(/Attendees \/ context from the recorder: Priya/.test(userMsg) && /The recorder's name: Sam/.test(userMsg), 'context and name passed');
  const offsets = [...userMsg.matchAll(/\[(\d+:\d+)\] Speaker (\d)A/g)].map(m => [m[1], m[2]]);
  check(offsets.length >= 3 && offsets[1][0] !== offsets[0][0], 'later parts are offset in time: ' + offsets.map(o => o.join('@')).join(' '));
  check((await page.textContent('.tldr')).includes('3 March'), 'TL;DR shown');

  await page.click('[data-tab=actions]');
  await page.screenshot({ path: path.join(OUT, '5-actions.png'), fullPage: true });
  await page.check('[data-action="0"]');
  await page.waitForTimeout(300);
  check((await page.textContent('.row.between .muted')).startsWith('1 open of 2'), 'ticking an action updates the count');

  await page.click('[data-tab=transcript]');
  check((await page.textContent('.who')).includes('Priya'), 'Claude speaker names applied to transcript');
  await page.click('.who');
  await page.fill('.inline-edit input[type=text]', 'Priya Shah');
  await page.click('.inline-edit .btn.primary');
  await page.waitForTimeout(200);
  const whos = await page.$$eval('.who', els => els.map(e => e.textContent));
  check(whos.filter(w => w === 'Priya Shah').length >= 2, 'rename applies to the same person across parts');
  await page.screenshot({ path: path.join(OUT, '6-transcript.png'), fullPage: true });

  await page.click('[data-tab=ask]');
  await page.fill('#askInput', 'What does Priya need to do?');
  await page.click('#askBtn');
  await page.waitForFunction(() => document.querySelectorAll('.msg.assistant').length === 1 && !document.querySelector('.msg.pending'));
  check((await page.textContent('.msg.assistant')).includes('revised plan'), 'Ask tab streams an answer');
  const chatCall = claudeCalls[claudeCalls.length - 1];
  check(chatCall.body.system[1].cache_control && /Priya Shah/.test(chatCall.body.system[1].text), 'chat sends cached transcript with renamed speaker');
  await page.screenshot({ path: path.join(OUT, '7-ask.png'), fullPage: true });

  await page.click('[data-tab=more]');
  await page.screenshot({ path: path.join(OUT, '8-more.png'), fullPage: true });

  // playback across files
  await page.click('#pPlay');
  await page.waitForTimeout(1200);
  const t = await page.textContent('#pTime');
  check(t !== '0:00', 'playback advances (' + t + ')');
  await page.$eval('#pSeek', el => { el.value = 9; el.dispatchEvent(new Event('change')); });
  await page.waitForTimeout(800);
  const t2 = await page.textContent('#pTime');
  check(/^0:(09|1\d)$/.test(t2), 'seeking into a later file works (' + t2 + ')');
  await page.click('#pPlay');

  // data survives a reload
  await page.reload();
  await page.waitForSelector('.tabs');
  check((await page.textContent('h1.mt')).includes('Launch date'), 'meeting persists after reload');

  // home list
  await page.goto(base + '#home');
  await page.waitForSelector('#mlist li[data-id]');
  check((await page.textContent('#mlist')).includes('1 to do'), 'home shows open action count');
  await page.screenshot({ path: path.join(OUT, '9-home-list.png') });

  // import a file
  const wavPath = path.join(OUT, 'tone.wav');
  const rate = 16000, secs = 2, n = rate * secs, buf = Buffer.alloc(44 + n * 2);
  buf.write('RIFF', 0); buf.writeUInt32LE(36 + n * 2, 4); buf.write('WAVEfmt ', 8); buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20); buf.writeUInt16LE(1, 22);
  buf.writeUInt32LE(rate, 24); buf.writeUInt32LE(rate * 2, 28); buf.writeUInt16LE(2, 32); buf.writeUInt16LE(16, 34); buf.write('data', 36); buf.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) buf.writeInt16LE(Math.round(Math.sin(i / 10) * 8000), 44 + i * 2);
  fs.writeFileSync(wavPath, buf);
  const before = sttCalls.length;
  await page.setInputFiles('#importFile', wavPath);
  await page.waitForSelector('.tabs', { timeout: 20000 });
  check(sttCalls.length === before + 1, 'imported file transcribed in one request');

  // error path: bad Claude key
  await page.unroute('https://api.anthropic.com/**');
  await page.route('https://api.anthropic.com/**', r => r.fulfill({ status: 401, contentType: 'application/json', body: JSON.stringify({ type: 'error', error: { type: 'authentication_error', message: 'invalid x-api-key' } }) }));
  await page.click('[data-act=reprocess]');
  await page.waitForSelector('.status.bad', { timeout: 20000 });
  check((await page.textContent('.status.bad')).includes('Claude API key was rejected'), 'friendly error for a bad key');
  check(!!(await page.$('.tabs')), 'earlier notes kept when a rewrite fails');
  await page.screenshot({ path: path.join(OUT, '10-error.png') });

  // dark mode + wide screen look
  const dark = await browser.newContext({ viewport: { width: 1024, height: 800 }, colorScheme: 'dark' });
  const dp = await dark.newPage();
  await dp.goto(base + '#home');
  await dp.waitForSelector('#goRecord');
  await dp.screenshot({ path: path.join(OUT, '11-dark-wide.png') });
  await dark.close();

  const real = errors.filter(e => !/favicon|fonts\.g|ERR_|401/.test(e));
  check(real.length === 0, 'no page errors' + (real.length ? ': ' + real.join(' | ') : ''));
  await browser.close();
  srv.close();
  console.log('\nAll checks passed. Screenshots in ' + OUT);
})().catch(e => { console.error(e); process.exit(1); });
