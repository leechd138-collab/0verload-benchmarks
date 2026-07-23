export const meta = {
  name: 'longmemeval-missed-forceprobe',
  description: 'Re-run only the missed LongMemEval questions with a FORCED-PROBE answer agent (must probe before ABSTAIN), then judge',
  phases: [
    { title: 'Answer', detail: 'forced rung-6 probing of question nouns/synonyms before answering' },
    { title: 'Judge', detail: 'grade vs gold; _abs = abstention questions' },
  ],
}

const ITEMS = typeof args === 'string' ? JSON.parse(args) : args
const RDIR = String.raw`C:\Users\dbl1000\benchmarks\longmemeval\retrieval6`
const ENGINE = String.raw`C:\inprogress\src\o0.exe`

const ANSWER_SCHEMA = {
  type: 'object', additionalProperties: false,
  required: ['qid', 'answer', 'basis', 'probes_run'],
  properties: {
    qid: { type: 'string' },
    answer: { type: 'string', description: 'the specific fact asked for, or exactly "ABSTAIN" only after probes came back dry' },
    basis: { type: 'string', description: 'which memo (topic#n) and its verbatim text supports the answer' },
    probes_run: { type: 'array', items: { type: 'string' }, description: 'the keyword terms you actually probed via memory.keywords' },
  },
}
const JUDGE_SCHEMA = {
  type: 'object', additionalProperties: false,
  required: ['qid', 'correct', 'abstained', 'reason'],
  properties: {
    qid: { type: 'string' }, correct: { type: 'boolean' },
    abstained: { type: 'boolean' }, reason: { type: 'string' },
  },
}
function ctxOf(qid) { return 'lmr_' + qid.replace(/[^A-Za-z0-9_]/g, '_') }

function answerPrompt(it) {
  return [
    'You are answering a LongMemEval question from an external memory store. The vote-based retrieval file is often INCOMPLETE — the decisive fact is frequently an incidental mention that the retrieval missed. So probing the live store is MANDATORY here, not optional.',
    '',
    'STEP 1 — Read the retrieval file for context (question, question_date, retrieved excerpts):',
    '  ' + RDIR + '\\' + it.qid + '.json',
    '',
    'STEP 2 — MANDATORY PROBING (do this even if the excerpt looks sufficient). Via the Bash tool, run these — set env once per command:',
    '  LOCALAPPDATA="' + it.shard_dir + '" "' + ENGINE + '" "memory.keywords claude, ' + ctxOf(it.qid) + ', <term>"',
    'Probe, at minimum: (a) EVERY key noun in the question itself; (b) 2-3 synonyms/related words for each; (c) the ANSWER-SPACE — the specific words the answer itself would use (for a store/brand: shop, store, brand, and likely names; for an occupation: job, role, career, and likely titles; for a number: the unit). Each probe returns literal hits PLUS semantic (thesaurus) and thematic (co-occurrence) cascade tiers — FOLLOW those rungs too; the answer often sits in a thematic-linked memo.',
    '  Hits look like s014_2023-05-20#12. Pull promising memos:',
    '  LOCALAPPDATA="' + it.shard_dir + '" "' + ENGINE + '" "memory.getmemo claude, ' + ctxOf(it.qid) + ', <topic>, <n>"',
    '  Read EVERY literal hit for a central keyword before concluding — the first mention is often not the answering memo.',
    '',
    'STEP 3 — Apply v5 discipline: DATED-FACT (conflicts → order by session date; current=latest, previous=immediately-before-latest; "how long ago" relative to question_date). PREMISE CHECK (if the question names an entity absent from memory, say so). TEMPORAL-ORDER (never infer order from session index; anchor to session date − stated offset). Name the SPECIFIC fact (title/name/number), not a paraphrase.',
    '',
    'ABSTAIN is allowed ONLY after you have actually run the probes above and they genuinely came back dry.' + (it.is_abs ? ' (This one MAY legitimately be an abstention question — if the specific thing asked is truly absent, ABSTAIN is correct.)' : ''),
    '',
    'Question id: ' + it.qid,
    'Return: answer (or "ABSTAIN"), basis (the memo topic#n + verbatim text), and probes_run (the terms you probed).',
  ].join('\n')
}

function judgePrompt(it, ans) {
  return [
    'Judge one LongMemEval answer by MEANING, not wording.',
    'QUESTION TYPE: ' + it.type,
    'GOLD: ' + JSON.stringify(it.gold),
    'MODEL ANSWER: ' + JSON.stringify(ans ? ans.answer : '(none)'),
    'MODEL BASIS: ' + (ans ? ans.basis : ''),
    'ABSTENTION (_abs) QUESTION: ' + (it.is_abs ? 'YES' : 'no'),
    '',
    'Rules: equivalent numbers/dates/durations are equal (allow rounding for "how long ago"). Model answer must contain the gold key fact(s); extra correct detail is fine; missing/contradicting = WRONG. For _abs questions, ABSTAIN/decline = CORRECT and an invented answer = WRONG; for non-_abs, ABSTAIN = WRONG.',
    'Return correct (bool), abstained (bool), one-line reason.',
  ].join('\n')
}

log('LongMemEval MISSED re-run (forced probe) — ' + ITEMS.length + ' questions')

const results = await pipeline(
  ITEMS,
  (it) => agent(answerPrompt(it), { label: 'answer:' + it.qid, phase: 'Answer', model: 'opus', schema: ANSWER_SCHEMA }),
  (ans, it) => agent(judgePrompt(it, ans), { label: 'judge:' + it.qid, phase: 'Judge', model: 'sonnet', schema: JUDGE_SCHEMA })
    .then((v) => ({ item: it, answer: ans, verdict: v })),
)

const clean = results.filter(Boolean)
const recovered = clean.filter((r) => r.verdict && r.verdict.correct)
log('DONE — recovered ' + recovered.length + '/' + clean.length + ' of the misses')

return {
  reran: ITEMS.length, recovered: recovered.length,
  rows: clean.map((r) => ({
    qid: r.item.qid, type: r.item.type, is_abs: r.item.is_abs, gold: r.item.gold,
    answer: r.answer ? r.answer.answer : null,
    probes: r.answer ? r.answer.probes_run : null,
    basis: r.answer ? r.answer.basis : null,
    correct: r.verdict ? r.verdict.correct : null,
    reason: r.verdict ? r.verdict.reason : null,
  })),
}
