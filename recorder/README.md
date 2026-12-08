# Minutes — meeting recorder for your phone

Record a meeting on your phone; when you stop, Minutes transcribes it and Claude writes it up:

- **Summary**: one-line outcome, a short write-up, key points, decisions (with the reason), next steps, next meeting
- **Actions**: every task with owner, due date and priority, grouped by person, tick them off; copy as a checklist
- **Notes**: the discussion grouped by topic, in order, with the specifics kept
- **Transcript**: who said what, with times; search it; tap a time to hear that moment; tap a name to rename a speaker
- **Ask**: chat about the meeting ("what did I commit to?", "draft a Slack update", "what was left open?")
- **More**: a ready-to-send follow-up email, open questions, risks and blockers, facts and figures, quotes, people, tone, and the moments you marked
- **Share / Copy / Download** the notes as Markdown, the transcript as text, and the audio

While recording: big timer, live level meter, pause/resume, **Mark** button for important moments (Claude is told about them), optional live captions, screen kept awake. Before recording you can say what the meeting is and who is there, which makes the notes much better (names, roles, purpose). You can also **import** an audio file, e.g. from Voice Memos.

## Install on your phone

It is a web app (no App Store): open it once over HTTPS, then *Add to Home Screen* (iPhone: Safari → Share → Add to Home Screen; Android: Chrome menu → Install app). It then opens full-screen like an app and works offline for recording.

Hosting: any static HTTPS host works because there is no server. With GitHub Pages turned on for this repository (Settings → Pages → deploy from the branch that contains `recorder/`), it is at `https://<user>.github.io/<repo>/recorder/`. Locally: `cd recorder && python3 -m http.server`, then open `http://localhost:8000` (the microphone needs HTTPS or localhost).

## Keys (Settings)

| What | Service | Notes |
|---|---|---|
| Summary, notes, Ask | Claude API key from [platform.claude.com](https://platform.claude.com/) | Default model Claude Opus 5.5; Sonnet 5.5 and Haiku 5.5 are cheaper options |
| Transcription | **OpenAI** key ([platform.openai.com/api-keys](https://platform.openai.com/api-keys)) | `gpt-4o-transcribe-diarize` gives speaker labels; `whisper-1` and `gpt-4o-transcribe` also offered |
| | or **Groq** key ([console.groq.com/keys](https://console.groq.com/keys)) | Whisper large v3 / turbo: very fast, no speaker labels |
| | or **Phone only** | Uses the browser's live captions while recording (best in Chrome on Android). Free, rougher, no speakers, can't do imported files |

Keys, recordings and notes are stored only on the phone (localStorage and IndexedDB). Audio goes only to the transcription service you picked, and the transcript only to Claude, each directly from the phone with your own key. Tell people when you record them; in many places you need their consent.

## How it works

| Part | File |
|---|---|
| Recording: MediaRecorder (Opus/WebM on Android, AAC/MP4 on iPhone) at 64 kbps; a new file every 10 minutes, the next one starting a moment before the last stops so nothing is lost; audio saved to IndexedDB every 4 s so a crash or closed tab loses almost nothing; wake lock; live captions | `js/recorder.js` |
| Transcription: each 10-minute file is one request (under the 25 MB / 20-minute limits); a large imported file is decoded on the phone and cut into 16 kHz WAV pieces; retries on 429/5xx | `js/transcribe.js` |
| Speaker matching: the diarizer's labels restart in every piece, so they are tagged with the piece number (`1A`, `2A`…) and Claude matches them to the same people (by name when the conversation makes it clear) | `js/transcribe.js`, `js/ai.js` |
| Notes: one streamed Claude request with a JSON-schema structured output (title, summary, decisions, actions, topics, email…), adaptive thinking, high effort, server-side refusal fallback on Opus/Sonnet; Ask uses the transcript as a cached system prompt | `js/ai.js` |
| Playback across the 10-minute files as one timeline | `js/player.js` |
| Storage, settings | `js/store.js` |
| UI, export | `js/app.js`, `index.html`, `styles.css` |
| Offline shell, installable app | `sw.js`, `manifest.webmanifest`, `icons/` |

`vendor/anthropic-sdk.mjs` is the official `@anthropic-ai/sdk` 1.11.0 bundled for the browser with esbuild (Apache-2.0); rebuild with
`echo "export { default } from '@anthropic-ai/sdk';" > e.mjs && npx esbuild e.mjs --bundle --format=esm --platform=browser --minify --outfile=vendor/anthropic-sdk.mjs` after `npm i @anthropic-ai/sdk`.

## Test

`node recorder/tests/e2e.cjs` (from the repo root; needs Playwright + Chromium) records 10 s from a fake microphone with 4-second files, and checks against mocked OpenAI and Claude APIs: file rotation, upload format, per-part speaker labels and time offsets, bookmarks and context in the prompt, structured output and fallback settings, every tab, ticking actions, renaming a speaker across parts, Ask streaming, playback and seeking across files, persistence after reload, import, and the error path. Screenshots go to a temp folder.

## Limits to know

- **Keep the app open and the screen on** while recording (it keeps the screen awake for you). A web app cannot record with the phone locked or while you are in another app; iPhone in particular pauses the microphone. A phone call also takes the microphone.
- The real OpenAI, Groq and Claude services were not reachable from the build environment, so the test uses mocked responses in their documented formats; the first real recording is the real test.
- Speaker labels across 10-minute parts are matched by Claude from context; check them in the Transcript tab and rename if needed (one tap renames that person everywhere).
- Importing a very long file (over ~20 minutes or 24 MB) has to be decoded on the phone first, which needs a lot of memory on older phones; recordings made in the app avoid this.
