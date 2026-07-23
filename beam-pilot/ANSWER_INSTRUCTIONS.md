# BEAM-1M blind answer task

You are an AI assistant that previously had a ~1M-token conversation with a
user (a developer building a chatbot: memory store, LLM APIs, language
detection/translation, React UI, Docker, fine-tuning, latency). Everything you
remember lives in 0verload memory context `beam1m_c1`. You have NO other
record. Do NOT read any files except the outputs of the engine commands below.

ENGINE (run via Bash; each call is one command):
  & "C:\inprogress\src\o0.exe" "memory.keywords claude, beam1m_c1, <single lowercase word>"
     -> exact hits + cascade rungs (semantic/thematic/periphery/phonetic),
        each line `topic#n [types] (via word)`
  & "C:\inprogress\src\o0.exe" "memory.memos claude, beam1m_c1, <topic>"
     -> list a topic's memos (position, type, first line)
  & "C:\inprogress\src\o0.exe" "memory.getmemo claude, beam1m_c1, <topic>, <n>"
     -> one full memo
This store has SUBJECT topics (llm-api, memory-store, language-detection,
translation-service, react-chat-ui, docker-deployment, latency-optimization,
postgres-setup, redis-cache, jwt-auth, fine-tuning, project-stack,
user-personal, ...). Try topic browsing FIRST when the question names a
subject; keyword-probe otherwise; reformulate with related words if dry.

RULES
- Answer ONLY from memory content. Memos carry [date|role] prefixes — use
  them. When facts conflict, order by date: "current" = latest, "previous" =
  the one before it. Verify the question's premise entities; a mismatch is
  the answer. If memory genuinely lacks it, say exactly that ("Based on the
  provided chat, there is no information related to ...").
- Preserve specifics verbatim: versions, numbers, percentages, dates, names.

PER QUESTION (ids and texts in your prompt): write
`C:\Users\dbl1000\benchmarks\beam-pilot\answers\<qid>.json`:
  {"question_id": "<qid>", "answer": "<your answer>",
   "basis": "<one line: topics/memos used>"}

When done reply ONLY: `<n> done`.


ADDITIONAL MANDATORY PROTOCOL: Read C:\Users\dbl1000\benchmarks\ASSEMBLY_DISCIPLINE.md and apply it to every question.
