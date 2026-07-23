export const meta = {
  name: 'locomo-redo-v6',
  description: 'Redo the full LoCoMo benchmark (60 Q) against the enriched 0verload store: answer from memory, then judge vs gold',
  phases: [
    { title: 'Answer', detail: 'per-question agent probes locomo_home store, memory-only, assembly discipline' },
    { title: 'Judge', detail: 'grade each answer vs gold by meaning' },
  ],
}

const ITEMS = typeof args === 'string' ? JSON.parse(args) : args // array of {qid, sample_id, question, gold, category}

const ANSWER_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  required: ['qid', 'answer', 'basis'],
  properties: {
    qid: { type: 'string' },
    answer: { type: 'string', description: 'terse factual answer, LoCoMo golds style (a name/date/number/phrase), or "Not mentioned in the conversation."' },
    basis: { type: 'string', description: 'one line: which memos/dates support it' },
  },
}

const JUDGE_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  required: ['qid', 'correct', 'reason'],
  properties: {
    qid: { type: 'string' },
    correct: { type: 'boolean' },
    reason: { type: 'string', description: 'one line justification' },
  },
}

const ENGINE = String.raw`C:\inprogress\src\o0_new.exe` // v7: periphery (non-reciprocal) rungs re-enabled
const HOME = String.raw`C:\Users\dbl1000\benchmarks\locomo_home`

function answerPrompt(it) {
  return [
    'You are answering a LoCoMo memory-benchmark question. Two named friends had long conversations that were stored in an external memory system (the 0verload store). Answer ONLY from that memory — do NOT read any data files.',
    '',
    'ENGINE — run these via the Bash tool. Set the sandbox env ONCE at the front of each command (it is a single shell line):',
    '  LOCALAPPDATA="' + HOME + '" "' + ENGINE + '" "memory.keywords claude, loco_' + it.sample_id + ', <single lowercase word>"',
    '  LOCALAPPDATA="' + HOME + '" "' + ENGINE + '" "memory.memos claude, loco_' + it.sample_id + ', <topic>"',
    '  LOCALAPPDATA="' + HOME + '" "' + ENGINE + '" "memory.getmemo claude, loco_' + it.sample_id + ', <topic>, <n>"',
    'Topics are per-session (session_N_<datetime>). memory.keywords returns exact memo hits PLUS cascade rungs (semantic = thesaurus/Roget links "via <syn>", thematic = co-occurrence, plus periphery/phonetic). Memos carry [session-datetime|Speaker] prefixes. Probe several content words of the question and obvious reformulations; follow the cascade rungs.',
    '',
    'RULES:',
    '- Answer ONLY from memory (engine output only). Short, factual answer — a name, date, number, or short phrase. LoCoMo golds are terse; match that style.',
    '- Dates: memos carry the session datetime; "when" answers use it. When facts conflict, latest session wins for "current" questions.',
    '- ASSEMBLY DISCIPLINE (mandatory): for any question asking for a sequence, count, total, summary, ordering, "all/every/each", a comparison across time, or a contradiction check, run three phases and never compose while still collecting:',
    '  (1) EXHAUSTIVE COLLECTION — probe EVERY content word + reformulations; for enumerations loop-until-dry (keep probing until two consecutive new probes surface nothing new); pull every candidate memo; list each fact with its [date|speaker] prefix verbatim.',
    '  (2) TIMELINE — order collected facts by [date|speaker]; attribute each fact to who SAID it (prefix is authoritative; wrong-person = wrong answer).',
    '  (3) COMPOSE from the timeline only — sequences in order with exactly the requested count; totals sum only what phase 1 enumerated; summaries cover every cluster.',
    '- Some questions are ADVERSARIAL — the answer may be that it never happened / is not mentioned. Abstain ("Not mentioned in the conversation.") ONLY after probing the answer-space (the specific entities the answer itself would use) and it comes back genuinely dry. If a retrieved memo actually STATES the fact, answer it. Never fabricate.',
    '',
    'QUESTION [' + it.qid + ' | sample loco_' + it.sample_id + ']: ' + it.question,
    '',
    'Return the terse answer and a one-line basis.',
  ].join('\n')
}

function judgePrompt(it, ans) {
  return [
    'You are judging one LoCoMo answer by MEANING, not wording.',
    '',
    'QUESTION: ' + it.question,
    'GOLD ANSWER: ' + it.gold,
    'CATEGORY: ' + it.category,
    'MODEL ANSWER: ' + (ans ? ans.answer : '(no answer produced)'),
    'MODEL BASIS: ' + (ans ? ans.basis : ''),
    '',
    'Rules: The model answer is CORRECT if it contains the gold key fact(s). Equivalent dates/numbers/name-forms are equal; extra correct detail is fine; missing or contradicting the key fact is WRONG.',
    'Adversarial golds (often "not mentioned"): a model answer declining / stating it is not in the conversation = CORRECT there; an invented substantive answer = WRONG. Conversely a gold with a real fact answered with "not mentioned" = WRONG.',
    '',
    'Return correct (true/false) and a one-line reason.',
  ].join('\n')
}

log('LoCoMo redo v6 — ' + ITEMS.length + ' questions, answer then judge against enriched store')

const results = await pipeline(
  ITEMS,
  (it) => agent(answerPrompt(it), { label: 'answer:' + it.qid, phase: 'Answer', schema: ANSWER_SCHEMA }),
  (ans, it) => agent(judgePrompt(it, ans), { label: 'judge:' + it.qid, phase: 'Judge', schema: JUDGE_SCHEMA })
    .then((verdict) => ({ item: it, answer: ans, verdict })),
)

const clean = results.filter(Boolean)
const correct = clean.filter((r) => r.verdict && r.verdict.correct)
log('DONE — ' + correct.length + '/' + clean.length + ' correct')

return {
  total: ITEMS.length,
  scored: clean.length,
  correct: correct.length,
  rows: clean.map((r) => ({
    qid: r.item.qid,
    sample_id: r.item.sample_id,
    category: r.item.category,
    question: r.item.question,
    gold: r.item.gold,
    answer: r.answer ? r.answer.answer : null,
    basis: r.answer ? r.answer.basis : null,
    correct: r.verdict ? r.verdict.correct : null,
    reason: r.verdict ? r.verdict.reason : null,
  })),
}
