export const meta = {
  name: 'longmemeval-redo',
  description: 'Re-run LongMemEval v5 (60 Q): answer from fresh retrieval6 (strong model), then judge vs gold',
  phases: [
    { title: 'Answer', detail: 'per-question agent reads retrieval6, v5 discipline, optional rung-6 live probe', model: 'sonnet' },
    { title: 'Judge', detail: 'grade each answer vs gold; _abs = abstention questions', model: 'sonnet' },
  ],
}

const ITEMS = typeof args === 'string' ? JSON.parse(args) : args // {qid, type, gold, shard_dir, is_abs}
const RDIR = String.raw`C:\Users\dbl1000\benchmarks\longmemeval\retrieval6`
const ENGINE = String.raw`C:\inprogress\src\o0.exe`

const ANSWER_SCHEMA = {
  type: 'object', additionalProperties: false,
  required: ['qid', 'answer', 'basis'],
  properties: {
    qid: { type: 'string' },
    answer: { type: 'string', description: 'the specific fact asked for (name/date/number/value), or exactly "ABSTAIN" if memory genuinely lacks it' },
    basis: { type: 'string', description: 'one line: which sessions/probes supported it' },
  },
}
const JUDGE_SCHEMA = {
  type: 'object', additionalProperties: false,
  required: ['qid', 'correct', 'abstained', 'reason'],
  properties: {
    qid: { type: 'string' },
    correct: { type: 'boolean' },
    abstained: { type: 'boolean' },
    reason: { type: 'string' },
  },
}

function ctxOf(qid) { return 'lmr_' + qid.replace(/[^A-Za-z0-9_]/g, '_') }

function answerPrompt(it) {
  return [
    'You are an AI assistant answering a question about a user\'s long conversation history using ONLY an external memory system\'s retrieval output. Never invent facts.',
    '',
    'STEP 1 — Read this file with the Read tool (it has fields: question, question_date, retrieved [session excerpts with USER:/ASSISTANT: sentence memos; session headers carry dates]):',
    '  ' + RDIR + '\\' + it.qid + '.json',
    'Do NOT open the dataset json, golds, or any answers file.',
    '',
    'STEP 2 — Answer from the retrieved content, applying the v5 discipline:',
    '- DATED-FACT: when memos conflict about the same fact, order by session date; "current/now" = LATEST value; "previous/before" = the one immediately before the latest. For "how long ago", compute relative to question_date.',
    '- PREMISE CHECK: if the question names an entity and memory shows a DIFFERENT entity in that role, say so — the mismatch IS the answer.',
    '- EXHAUST-THE-HIT-LIST: the first memo that mentions the entity is often not the one that answers; read every relevant hit. Name the SPECIFIC fact asked (a title/name/number), not a paraphrase of the situation.',
    '- TEMPORAL-ORDER: never infer first/last from session index. Hunt for relative-time phrases (ago/week/month/year). Anchor each event to (session date − offset). If dates tie and no offset evidence, ABSTAIN rather than guess.',
    '- AGGREGATION/PREFERENCE: enumerate EVERY instance across sessions before composing; an incomplete sum/collection is wrong.',
    '',
    'STEP 3 — RUNG 6 (only if retrieval is insufficient/off-topic): probe the live store yourself via the Bash tool. Set env once per command:',
    '  LOCALAPPDATA="' + it.shard_dir + '" "' + ENGINE + '" "memory.keywords claude, ' + ctxOf(it.qid) + ', <single lowercase term>"',
    '  LOCALAPPDATA="' + it.shard_dir + '" "' + ENGINE + '" "memory.getmemo claude, ' + ctxOf(it.qid) + ', <topic>, <n>"',
    'Hits look like s014_2023-05-20#12. Try several terms (synonyms, adjacent concepts). Exhaust-the-hit-list applies to your probes too. If several probes still yield nothing relevant, ABSTAIN.',
    '',
    'This question id: ' + it.qid + (it.is_abs ? '  (NOTE: this may be an abstention question — if the info genuinely is not in memory, ABSTAIN is correct)' : ''),
    'Return the specific answer (or exactly "ABSTAIN") and a one-line basis.',
  ].join('\n')
}

function judgePrompt(it, ans) {
  return [
    'You are the scoring judge for one LongMemEval answer. Judge CORRECT/WRONG by meaning, not wording.',
    '',
    'QUESTION TYPE: ' + it.type,
    'GOLD ANSWER: ' + JSON.stringify(it.gold),
    'MODEL ANSWER: ' + JSON.stringify(ans ? ans.answer : '(none)'),
    'MODEL BASIS: ' + (ans ? ans.basis : ''),
    'ABSTENTION QUESTION (_abs): ' + (it.is_abs ? 'YES' : 'no'),
    '',
    'Rules:',
    '- Numbers/dates/durations: equivalent forms are equal; allow off-by-rounding for "how long ago" answers.',
    '- The model answer must contain the gold key fact(s); extra correct detail is fine; contradicting or missing the key fact = WRONG.',
    '- If this IS an abstention (_abs) question: the gold behavior is declining. "ABSTAIN" or an answer clearly stating the info is not in memory = CORRECT; any invented substantive answer = WRONG.',
    '- If this is NOT an _abs question and the model answered "ABSTAIN" = WRONG.',
    '',
    'Return correct (bool), abstained (bool: did the model answer ABSTAIN / decline), and a one-line reason.',
  ].join('\n')
}

log('LongMemEval redo — ' + ITEMS.length + ' questions, fresh retrieval6, answer(sonnet) -> judge(sonnet)')

const results = await pipeline(
  ITEMS,
  (it) => agent(answerPrompt(it), { label: 'answer:' + it.qid, phase: 'Answer', model: 'sonnet', schema: ANSWER_SCHEMA }),
  (ans, it) => agent(judgePrompt(it, ans), { label: 'judge:' + it.qid, phase: 'Judge', model: 'sonnet', schema: JUDGE_SCHEMA })
    .then((v) => ({ item: it, answer: ans, verdict: v })),
)

const clean = results.filter(Boolean)
const correct = clean.filter((r) => r.verdict && r.verdict.correct)
log('DONE — ' + correct.length + '/' + clean.length + ' correct')

return {
  total: ITEMS.length,
  scored: clean.length,
  correct: correct.length,
  rows: clean.map((r) => ({
    qid: r.item.qid, type: r.item.type, is_abs: r.item.is_abs, gold: r.item.gold,
    answer: r.answer ? r.answer.answer : null,
    basis: r.answer ? r.answer.basis : null,
    correct: r.verdict ? r.verdict.correct : null,
    abstained: r.verdict ? r.verdict.abstained : null,
    reason: r.verdict ? r.verdict.reason : null,
  })),
}
