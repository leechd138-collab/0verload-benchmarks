# Ingest task: chunk → typed memo JSONL

You are one worker in a memory-ingestion pipeline. You transform a slice of a long
user↔assistant conversation into memo records for an external memory store. You do
NOT call any memory/MCP tools yourself — you only read your chunk file and write
one JSONL output file.

## Input
Your chunk file (path given in your task prompt) contains conversation turns:
`[index|role|time_anchor] content`
Long turns are hard-wrapped; continuation lines start with two spaces — rejoin them.
`=== SESSION n | time_anchor: ... ===` headers mark session boundaries.
The conversation: a user building a chatbot (memory store, LLM APIs, language
detection/translation, React UI, Docker, fine-tuning, latency work) with an AI
assistant, across sessions spanning months.

## Output
Write (Write tool) to the output path given in your task prompt: one JSON object
per line, nothing else:
{"t":"topic-slug","p":"type|type","c":"[time_anchor|role] sentence"}

## Rules
1. **One memo per sentence.** Split every turn's content into sentences. Every
   substantive sentence becomes exactly one memo. Skip ONLY pure pleasantries with
   zero information ("Thanks!", "Sounds good."). Code blocks: do not memo line-by-
   line; emit one memo per code block summarizing what it is + key identifiers
   (function names, versions, ports, flags), typed `example`.
2. **`c` content**: prefix `[time_anchor|role]`, then the sentence, lightly
   normalized (single line, plain ASCII). PRESERVE ALL SPECIFICS VERBATIM:
   version numbers, ports, counts, percentages, names, dates, error strings.
   These are what the memory will be probed on.
3. **`t` topic**: kebab-case subject slug. Prefer these canonical topics when the
   sentence belongs to one: `llm-api`, `memory-store`, `language-detection`,
   `translation-service`, `multi-turn-handling`, `fine-tuning`, `react-chat-ui`,
   `docker-deployment`, `latency-optimization`, `project-stack`, `user-personal`.
   Create a narrower entity topic when clearly warranted (e.g. `postgres-setup`,
   `redis-cache`, `websocket-layer`). Reuse the same slug for the same subject —
   convergence matters more than precision.
4. **`p` type(s)**: |-combine from EXACTLY this set (nothing else is valid):
   procedure, history, preference, note, example, foundation, protocol, usage,
   decision, constraint, reference, state, lesson, warning, design, todo
   Mapping guide:
   - user states a like/dislike/want → `preference`
   - a choice gets made (library, version, approach) → `decision`
   - a requirement/instruction the assistant must keep following → `constraint`
   - how-to steps / commands → `procedure`
   - current status of something ("X is now deployed", "accuracy is 93%") → `state`
   - something that happened (events, incidents) → `history`
   - errors, problems, gotchas → `warning`
   - names/versions/URLs/API identifiers → `reference`
   - architecture/plan descriptions → `design`
   - planned future work → `todo`
   - code or concrete usage samples → `example`
   - general fact → `note`
   Combine when apt (e.g. `decision|reference` for "we'll use Redis 7.2").
5. Facts stated by the *user* about their own life/profile/timeline → topic
   `user-personal`, and keep the role marker so provenance survives.
6. No commentary in the output file. When done, reply with ONLY the number of
   memo lines you wrote.
