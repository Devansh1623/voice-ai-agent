# Voice AI Agent for repair visit confirmation

Calls each customer booked for tomorrow, confirms the visit, collects details in Hindi or English, and builds the technicians' schedule. Unclear or dangerous cases go to a human. Built for the Shramii AI/ML intern assignment. Calls are a text simulation and all data is mock data.

| What was asked | Where |
|---|---|
| Three agents, routing, human handoff | [app/graph.py](app/graph.py), diagram in [docs/flow.md](docs/flow.md) |
| Model calls, prompts, structured output | [app/llm.py](app/llm.py) |
| RAG on the FAQ and price list | [app/rag.py](app/rag.py), [data/faq.md](data/faq.md) |
| Results for the 8 test cases | [results/test_cases.md](results/test_cases.md) |
| Full day of 10 calls, with both database outputs | [results/full_day.txt](results/full_day.txt) |
| Table schema and SQL query | [db/schema.sql](db/schema.sql), [db/schedule_by_technician.sql](db/schedule_by_technician.sql) |
| MongoDB query for human cases | [db/human_cases.mongodb.js](db/human_cases.mongodb.js) |
| Integration design | [docs/integration.md](docs/integration.md) |
| 10 fine-tuning samples | [finetune/samples.jsonl](finetune/samples.jsonl) |

## Setup

You need Python 3.11, Docker and [Ollama](https://ollama.com).

```
docker compose up -d
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
python -m venv .venv
.venv\Scripts\activate          (on Linux or Mac: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          (on Linux or Mac: cp .env.example .env)
```

Docker runs MongoDB on port 27018, so set `MONGO_URL=mongodb://127.0.0.1:27018` in `.env`. To use Gemini in place of the local model, set `LLM_PROVIDER=gemini` and `GEMINI_API_KEY`.

## Run

```
python cases.py            the 8 test cases, writes results/test_cases.md
python run_day.py          all 10 calls, then the final schedule
python call_me.py 1        you type the customer's side
python check_model.py      accuracy on 10 replies and 8 FAQ questions
python -m pytest           rules and booking checks
```

Each run resets the mock data.

## How it works

1. **Calling agent** reads the menu, saves every keypress to PostgreSQL, and tries twice on no answer or a wrong key.
2. **Detail agent** asks for the problem, landmark and time, one at a time. LangChain turns each reply into a fixed JSON shape (the `Reply` model). The 10 fine-tuning samples double as worked examples in the prompt.
3. **Decision agent** keeps, moves or cancels each visit. After all calls it offers open slots to the waiting list by priority, then by longest wait. It waits until the end so that customers who want to move choose first.
4. **Human handoff** puts the case in a queue with a reason. If the customer only asked something the FAQ does not cover, the question goes to a human and the call carries on.

### Main choices

- **The model reads language. Code makes bookings.** The decision agent uses plain rules, because a schedule must be correct every time and easy to explain.
- **Danger, "do not call me" and "not home" are checked by fixed words first**, in Hindi and English. These work even when the model is down.
- **Facts beat labels.** The small model often extracts the right landmark or time but adds a wrong label such as "not home". The code trusts the facts, and the model alone can never cancel a visit or free a slot.
- **RAG never writes its own prices.** Search finds the three closest FAQ entries, the model picks the one that answers or none, and the agent reads out the written answer word for word.
- **When unsure, do not confirm.** Words like "maybe" or "शायद" cancel the model's certainty. The agent suggests one real slot, then hands over if it is still unclear.
- **The latest answer wins.** Pressing 1 and then saying "I will not be home" frees the slot.
- **An unanswered call keeps its slot on hold.** The customer did not cancel, so a human decides whether to release it.
- **Waiting list customers are booked as provisional.** They still need a confirmation call.

## Why two databases

**PostgreSQL** holds customers, visits, technicians, the waiting list, call responses and the schedule. These are linked facts with fixed columns, and a wrong or double entry sends someone to the wrong home. It gives us foreign keys, transactions and unique rules.

**MongoDB** holds transcripts, extracted JSON and decision logs. Their length and fields differ from call to call, they are read as a whole document, and the JSON shape will change as the agent improves.

**No double booking:** `UNIQUE (technician_id, visit_date, slot_id)` on the `schedule` table. The code does not check first and then write, because another call could take the slot in between. It writes, and the database refuses a clash. `tests/test_schedule.py` runs two bookings at the same time for the last place and checks that only one gets it.

## LangSmith traces

Set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` in `.env`.

- Successful trace: [open in LangSmith](https://smith.langchain.com/public/e2b0664f-efc4-4079-8107-0ab14853b45b/r) (`python cases.py 5`)
- Failed trace: [open in LangSmith](https://smith.langchain.com/public/9328097b-2328-4293-8892-db801b8b7098/r) (`python run_day.py --break-model`). The model call fails, and the affected visits go to a human instead of being confirmed on a guess.

## Limits

- Speech is not included. Replies are typed or scripted text. `app/line.py` is the one place a phone service would connect.
- Any technician can repair any appliance, and travel time is not considered.
- Only tomorrow is planned. A customer who wants another day goes to a human.
- The small local model can misread long or mixed replies. The fixed rules and the handoff limit the damage, and a larger model reads better.
- The word lists cover common phrases, not every way to describe danger. The model is the second check.
