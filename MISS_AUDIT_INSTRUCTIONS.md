# Miss audit — reachability diagnosis + thesaurus mining

For each assigned missed question, decide WHY it was missed and mine the
vocabulary gap if there is one. You may read the benchmark's gold/judged/answer
files (you are an auditor, not a test-taker) and probe the engine.

ENGINE PROBING (Bash; set the right sandbox for the benchmark, given in your
prompt): & "C:\inprogress\src\o0.exe" "memory.keywords claude, <ctx>, <word>"
— output rungs: exact / semantic / thematic / *-periphery / phonetic.
`memory.getmemo`/`memory.memos` to inspect. First call in a sandbox can take
~1-2 min (warm-up); be patient.

PER MISS:
1. From the gold record, identify the KEY FACT(s) and (if present) the gold
   evidence sessions/turns.
2. Extract the question's content words. Probe each through the engine in the
   question's context. Determine: could ANY rung reach a memo carrying the
   key fact?
3. Classify:
   - "assembly": the fact-bearing memos ARE reachable (some rung hits them),
     but the answer required joining/enumerating/ordering many pieces or the
     agent misused what was reachable.
   - "data-gap": NO rung bridges any question word to the fact-bearing memos
     — and name the missing pair(s): question-word -> memo-word that SHOULD
     have been associated (e.g. "dessert -> baking", "studio -> dance").
     Only pure-alphabetic single words, lowercase.
   - "other": anything else (explain).
4. Append one JSON line per miss to the output file given in your prompt:
   {"qid": "...", "bucket": "assembly|data-gap|other",
    "missing_pairs": [["worda","wordb"], ...], "note": "<one line>"}

When done reply ONLY: `<n> audited: <a> assembly, <d> data-gap, <o> other`.
