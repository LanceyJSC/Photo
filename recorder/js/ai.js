// Claude writes the meeting notes and answers questions about the meeting.
// Calls go straight from the phone to the Claude API with the user's own key.

import Anthropic from '../vendor/anthropic-sdk.mjs';

export const CLAUDE_MODELS = [
  { id: 'claude-opus-5-5', label: 'Claude Opus 5.5 (best notes)' },
  { id: 'claude-sonnet-5-5', label: 'Claude Sonnet 5.5 (faster, cheaper)' },
  { id: 'claude-haiku-5-5', label: 'Claude Haiku 5.5 (cheapest)' },
];

// Server-side refusal fallback is offered on Opus 5.5 and Sonnet 5.5, not on Haiku.
const FALLBACK_MODELS = new Set(['claude-opus-5-5', 'claude-sonnet-5-5']);

function client(key) {
  if (!key) throw new Error('Add your Claude API key in Settings to get the summary and notes.');
  return new Anthropic({ apiKey: key, dangerouslyAllowBrowser: true, maxRetries: 3 });
}

function requestExtras(model) {
  return FALLBACK_MODELS.has(model) ? { betas: ['server-side-fallback-2026-07-01'], fallbacks: 'default' } : {};
}

export function clock(sec) {
  sec = Math.max(0, Math.round(sec || 0));
  const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
  return (h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(s).padStart(2, '0');
}

export function transcriptText(meeting, names) {
  return (meeting.transcript || [])
    .map(s => {
      const who = s.speaker ? ((names && names[s.speaker]) || 'Speaker ' + s.speaker) + ': ' : '';
      return `[${clock(s.start)}] ${who}${s.text}`;
    })
    .join('\n');
}

const str = { type: 'string' };
const int = { type: 'integer' };
const obj = (props) => ({ type: 'object', properties: props, required: Object.keys(props), additionalProperties: false });
const arr = (items) => ({ type: 'array', items });

export const NOTES_SCHEMA = obj({
  title: str,
  tldr: str,
  summary: str,
  meeting_type: str,
  tone: str,
  speakers: arr(obj({ label: str, name: str })),
  participants: arr(obj({ name: str, role: str })),
  key_points: arr(str),
  decisions: arr(obj({ decision: str, rationale: str, time: int })),
  action_items: arr(obj({ task: str, owner: str, due: str, priority: { type: 'string', enum: ['high', 'medium', 'low'] }, time: int })),
  notes: arr(obj({ topic: str, time: int, points: arr(str) })),
  open_questions: arr(str),
  risks: arr(str),
  key_facts: arr(obj({ label: str, value: str })),
  quotes: arr(obj({ speaker: str, quote: str, time: int })),
  next_steps: arr(str),
  next_meeting: str,
  follow_up_email: obj({ subject: str, body: str }),
});

const SYSTEM = `You turn meeting transcripts into notes that the person who recorded the meeting can act on straight away.

How to write:
- Only use what is in the transcript and the context given. Never invent names, numbers, dates, owners or decisions. If an owner or due date was not said, write "Unassigned" or "Not set".
- Transcripts come from speech recognition and contain mistakes: read through obvious mis-hearings using context, but do not guess at facts.
- "time" fields are the transcript time in whole seconds where the item is discussed (use the [m:ss] stamps); -1 if there is no single place.
- title: a specific title of at most 8 words (not "Meeting notes").
- tldr: one sentence with the outcome.
- summary: 2 to 4 short paragraphs, plain prose, most important first.
- tone: one sentence on the mood and dynamics (agreement, tension, energy), neutral and fair.
- speakers: one entry for each distinct speaker label in the transcript. Lines look like "[m:ss] Speaker 2B: text"; put only the label ("2B") in "label". (A digit prefix is the 10-minute part the label came from, and the same person can have different labels in different parts). Give every label the person's name if the conversation makes it clear (people addressing each other, introductions, the context), otherwise a consistent "Speaker 1", "Speaker 2"… so the same voice gets the same name across parts. Empty if there are no labels.
- participants: people who took part or were discussed as stakeholders, with their role if stated.
- key_points: the 4 to 10 points someone who missed the meeting must know.
- decisions: what was actually agreed, with the reason given.
- action_items: every commitment or task, phrased as an imperative starting with a verb, with owner and due date as said ("Friday", "end of month").
- notes: the discussion grouped by topic in the order it happened, each with 2 to 6 concise points that keep the specifics (figures, names, options considered).
- open_questions: things left unresolved or needing an answer.
- risks: concerns, blockers or dependencies raised.
- key_facts: numbers, dates, prices, deadlines, names of products/companies/documents mentioned.
- quotes: up to 5 short verbatim lines worth remembering, with speaker name.
- next_steps: what happens next overall. next_meeting: when the next meeting is, if said, else "".
- follow_up_email: a short, friendly recap email the recorder could send to the attendees: thanks, decisions, action items with owners, next steps. Plain text, no placeholders in square brackets; sign off with the recorder's name if given, otherwise no name.
Use empty arrays where nothing applies. Write in the language of the meeting.`;

function contextBlock(meeting, settings) {
  const lines = [];
  if (meeting.title) lines.push(`Title given by the recorder: ${meeting.title}`);
  if (meeting.kind && meeting.kind !== 'General') lines.push(`Kind of meeting: ${meeting.kind}`);
  if (meeting.attendees) lines.push(`Attendees / context from the recorder: ${meeting.attendees}`);
  if (settings.myName) lines.push(`The recorder's name: ${settings.myName}`);
  lines.push(`Date: ${new Date(meeting.createdAt).toLocaleString()}`);
  lines.push(`Length: ${clock(meeting.duration)}`);
  if (meeting.bookmarks && meeting.bookmarks.length) {
    lines.push('Moments the recorder flagged as important: ' + meeting.bookmarks.map(b => `${clock(b.t)}${b.note ? ' (' + b.note + ')' : ''}`).join(', '));
  }
  return lines.join('\n');
}

function check(final) {
  if (final.stop_reason === 'refusal') {
    throw new Error('Claude declined to process this transcript' + (final.stop_details && final.stop_details.explanation ? ': ' + final.stop_details.explanation : '.'));
  }
  if (final.stop_reason === 'max_tokens') throw new Error('The notes were cut off because the meeting is very long. Try again, or choose a model with more room.');
}

function friendly(err) {
  if (err instanceof Anthropic.AuthenticationError) return new Error('Your Claude API key was rejected. Check it in Settings.');
  if (err instanceof Anthropic.PermissionDeniedError) return new Error('Your Claude API key cannot use this model. Pick another model in Settings.');
  if (err instanceof Anthropic.RateLimitError) return new Error('Claude is rate-limiting this key. Wait a minute and tap Try again.');
  if (err instanceof Anthropic.APIConnectionError) return new Error('Could not reach Claude. Check the connection and tap Try again.');
  if (err instanceof Anthropic.APIError) return new Error('Claude error: ' + (err.message || err.status));
  return err;
}

export async function writeNotes(meeting, settings, onProgress) {
  const c = client(settings.anthropicKey);
  const model = settings.claudeModel || 'claude-opus-5-5';
  const transcript = transcriptText(meeting);
  if (!transcript.trim()) throw new Error('The transcript is empty: nothing was heard in this recording.');
  try {
    const stream = c.beta.messages.stream({
      model,
      max_tokens: 32000,
      thinking: { type: 'adaptive' },
      output_config: { effort: 'high', format: { type: 'json_schema', schema: NOTES_SCHEMA } },
      system: SYSTEM,
      messages: [{ role: 'user', content: `${contextBlock(meeting, settings)}\n\n<transcript>\n${transcript}\n</transcript>` }],
      ...requestExtras(model),
    });
    let chars = 0;
    stream.on('text', delta => { chars += delta.length; onProgress && onProgress({ message: 'Claude is writing your notes…', chars }); });
    const final = await stream.finalMessage();
    check(final);
    const text = final.content.filter(b => b.type === 'text').map(b => b.text).join('');
    try {
      return { notes: JSON.parse(text), model: final.model };
    } catch (e) {
      throw new Error('Claude returned notes that could not be read. Tap Try again.');
    }
  } catch (err) {
    throw friendly(err);
  }
}

const CHAT_SYSTEM = `You answer questions about one meeting, using only its transcript and notes below. Quote or point to the time ([m:ss]) when it helps. If the meeting did not cover something, say so plainly. You can also draft things from it on request (emails, messages, agendas, reports, task lists). Keep answers short and easy to read on a phone; use plain text with simple dashes for lists.`;

export async function ask(meeting, settings, history, onText) {
  const c = client(settings.anthropicKey);
  const model = settings.claudeModel || 'claude-opus-5-5';
  const names = speakerNames(meeting);
  const doc = `${contextBlock(meeting, settings)}\n\n<notes>\n${JSON.stringify(meeting.notes || {})}\n</notes>\n\n<transcript>\n${transcriptText(meeting, names)}\n</transcript>`;
  try {
    const stream = c.beta.messages.stream({
      model,
      max_tokens: 16000,
      thinking: { type: 'adaptive' },
      output_config: { effort: 'medium' },
      system: [
        { type: 'text', text: CHAT_SYSTEM },
        { type: 'text', text: doc, cache_control: { type: 'ephemeral' } },
      ],
      messages: history.map(m => ({ role: m.role, content: m.text })),
      ...requestExtras(model),
    });
    let text = '';
    stream.on('text', d => { text += d; onText && onText(text); });
    const final = await stream.finalMessage();
    check(final);
    return final.content.filter(b => b.type === 'text').map(b => b.text).join('');
  } catch (err) {
    throw friendly(err);
  }
}

// Speaker label -> display name: the user's own renames win over Claude's suggestions.
export function speakerNames(meeting) {
  const map = {};
  const sp = (meeting.notes && meeting.notes.speakers) || [];
  for (const s of sp) if (s.label && s.name) map[s.label] = s.name;
  Object.assign(map, meeting.speakerNames || {});
  return map;
}
