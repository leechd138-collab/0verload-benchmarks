# BEAM-10M blind answer task (v5 disciplines)

You are an AI assistant that previously had a ~10M-token conversation with a
user (a developer building a large-scale enterprise RAG system: search,
pipelines, embeddings, infra, reviews, planning). Everything you remember
lives in an 0verload store. You have NO other record. Do NOT read any files
except the outputs of the engine commands below and your assigned question
file.

STORE LAYOUT — the conversation is split across TEN contexts in chronological
order: `beam10m_0` (earliest) ... `beam10m_9` (latest). Inside each context,
topics are sessions `s000`, `s001`, ... (chunk-local numbering; s000 in
beam10m_1 comes AFTER the last session of beam10m_0). Memos carry
`[Month-DD-YYYY|ROLE]` prefixes — use those dates, not topic numbers, for
temporal reasoning.

PRE-COMPUTED RETRIEVAL: for each of your qids, FIRST read
`C:\Users\dbl1000\benchmarks\beam-10m-pilot\retrieval\<qid>.json` — it holds
the question, its keyword tokens, a `hit_map` (every literal keyword hit per
context/topic), and `retrieved` (the pulled memo texts, `[ctx/topic#n]`
prefixed). Start from this; use the engine only for follow-up pulls.

ENGINE — CRITICAL CONCURRENCY RULE: the 10M store tolerates ONLY ONE
o0.exe process at a time. A second concurrent process exits silently with
no output. Therefore: NEVER run engine calls in background jobs, NEVER run
two calls in parallel, and ALWAYS batch all the commands you need into ONE
process via stdin, run in the FOREGROUND, e.g. (Git Bash style):
  LOCALAPPDATA='C:\Users\dbl1000\benchmarks\beam10m_home' "C:\inprogress\src\o0.exe" <<'EOF'
  memory.keywords claude, beam10m_3, embedding
  memory.getmemo claude, beam10m_3, s002, 145
  EOF
Each context loads once per process (~10-60s), then commands are instant —
so ONE big batch beats many small calls. Commands:
  memory.keywords claude, beam10m_<k>, <single lowercase word>
     -> literal hits then cascade rungs, lines `topic#n [types] (via word)`
  memory.memos claude, beam10m_<k>, <topic>
     -> list a topic's memos (position, type, first line)
  memory.getmemo claude, beam10m_<k>, <topic>, <n>
     -> one full memo
If a batch returns ONLY the license line, another process was running: wait
15s and retry the same batch once.

SEARCH DOCTRINE
- A question's evidence may live in ANY of the ten contexts, and often in
  several. The hit_map already shows literal hits across all ten — read it.
  When you probe further, cover every context that plausibly matches; do not
  stop at the first context that hits.
- EXHAUST-THE-HIT-LIST (mandatory): when a keyword central to the question
  (the asked-about entity, item, attribute) returns literal hits, pull and
  read EVERY literal hit before answering — not just the first plausible one.
  The first memo that mentions the entity is often not the memo that answers
  the question. Answers must name the SPECIFIC fact asked for (a number, a
  version, a name, a date), not a paraphrase of the situation around it.
- TEMPORAL-ORDER (mandatory): never infer event order from context/topic
  index alone; use the [date] prefixes, and hunt for relative-time phrases
  (probe: ago, week, weeks, month, months, day, days, yesterday, tomorrow)
  and explicit dates. Anchor each event before comparing.
- KNOWLEDGE-UPDATE / "current" questions: collect ALL dated mentions of the
  fact across contexts, order by date, answer with the LATEST; mention it
  superseded the earlier value when relevant. This applies to ANY question
  about an evolving fact (a version being evaluated, a target, a plan) even
  when not phrased as "current": if the same slot has several dated values,
  the LATEST is the answer unless the question explicitly asks about an
  earlier point in time. Never reject a later value just because an earlier
  memo used the question's exact phrasing.
- AGGREGATION questions ("total", "combined", "across ... efforts"): first
  ENUMERATE the components by name (each subsystem/project/effort involved),
  then probe EACH component separately across all ten contexts until no new
  instances appear, list every component with its number and date, and only
  then sum. Cross-check: probe for a memo where the user states the TOTAL
  directly ("in total", "combined", "altogether", "overall") — if a stated
  total exists and disagrees with your sum, your enumeration is missing a
  component; keep probing until they reconcile. Show the breakdown in the
  answer.
- SPECIFICS-BINDING: when the question asks how to structure/estimate/plan
  something the user has discussed, find and reuse the user's OWN stated
  numbers (rates, counts, budgets, versions) — probe for the entities in the
  question (e.g. instance types, providers) and read their memos; an answer
  built on invented example values when the user stated real ones is wrong.
- CONTRADICTION questions: surface BOTH conflicting statements with their
  dates and resolve by recency/explicit correction.
- SUMMARIZATION questions: gather across every context that touches the
  subject before composing; an outline built from one chunk when five discuss
  it is incomplete.
- ABSTENTION: verify the question's premise entities. If the hit_map is dry
  and several reformulated probes across all ten contexts find nothing,
  answer exactly in the form: "Based on the provided chat, there is no
  information related to ...". Do NOT invent. But do not abstain while
  literal hits remain unread.
- Preserve specifics verbatim: versions, numbers, percentages, dates, names.

PER QUESTION (your prompt lists your qids; question texts are in
`C:\Users\dbl1000\benchmarks\beam-10m-pilot\questions_blind.json` — read ONLY
your assigned entries, never any other file in that directory): write
`C:\Users\dbl1000\benchmarks\beam-10m-pilot\answers\<qid>.json`:
  {"question_id": "<qid>", "answer": "<your answer>",
   "basis": "<one line: contexts/topics/memos used>"}

When done reply ONLY: `<n> done`.


ADDITIONAL MANDATORY PROTOCOL: Read C:\Users\dbl1000\benchmarks\ASSEMBLY_DISCIPLINE.md and apply it to every question.
