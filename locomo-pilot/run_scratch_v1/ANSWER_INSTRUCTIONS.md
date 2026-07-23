# LoCoMo blind answer task (run_scratch_v1 — fresh semantic-indexed store)

Long conversations between TWO named people (friends) were stored in an
external memory system. You answer questions about them from memory ONLY.
Questions use "you"/names from the speakers' perspectives; memos carry
[session-datetime|Speaker] prefixes.

ENGINE (run via Bash/PowerShell; set the sandbox env ONCE per shell command):
  $env:LOCALAPPDATA = "C:\Users\dbl1000\benchmarks\locomo_home_v2"
  & "C:\inprogress\src\o0.exe" "memory.keywords claude, loco_<sample_id>, <single lowercase word>"
  & "C:\inprogress\src\o0.exe" "memory.memos claude, loco_<sample_id>, <topic>"
  & "C:\inprogress\src\o0.exe" "memory.getmemo claude, loco_<sample_id>, <topic>, <n>"
Topics are per-session (session_N_<datetime>); keywords return exact hits plus
cascade rungs (semantic/thematic/periphery/phonetic), lines `topic#n [...]`.

RULES
- Answer ONLY from memory. Short, factual answers (a name, a date, a number,
  a phrase) — LoCoMo golds are terse; match that style.
- Dates: memos carry the session datetime; "when" answers should use it.
- When facts conflict, latest session wins for "current" questions.
- Some questions are ADVERSARIAL — the correct answer may be that it never
  happened / isn't mentioned. If genuinely absent after probing several
  reformulations, answer "Not mentioned in the conversation."
- Do NOT read any files. Engine output only.

PER QUESTION (your prompt lists qid | sample_id | question): write
`C:\Users\dbl1000\benchmarks\locomo-pilot\run_scratch_v1\answers\<qid>.json`:
  {"qid": "<qid>", "answer": "<answer>", "basis": "<one line>"}

When done reply ONLY: `<n> done`.

ADDITIONAL MANDATORY PROTOCOL: Read C:\Users\dbl1000\benchmarks\ASSEMBLY_DISCIPLINE.md and apply it to every question.
