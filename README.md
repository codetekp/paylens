# PayLens: an AI payments analyst on Adyen's DABstep benchmark

[![tests](https://github.com/codetekp/paylens/actions/workflows/tests.yml/badge.svg)](https://github.com/codetekp/paylens/actions)

Helps merchants understand their payment fees: ask a question in plain English and get a checked number, not a guess.

PayLens answers plain-English questions about card payments, fee rules and a merchant manual.
An LLM plans the work and writes small Python programs that call verified tools; the tools do
every money calculation exactly, a search over the manual finds the right sections, a FastAPI
endpoint serves it, and an evaluation measures accuracy, latency, tokens and cost.

> Prototype built in December 2026 to learn agent design, RAG and evaluation. It runs on the public
> DABstep data (Adyen + Hugging Face), not on live merchant data.

## What it does

Every card payment costs the shop a fee, and the fee depends on nine conditions at once: card scheme,
credit or debit, domestic or international, ACI, account type, MCC, capture delay, monthly volume and
monthly fraud level. DABstep has 138,236 payments, 30 shops, 1,000 fee rules and a merchant manual.

Example questions PayLens answers:
- "For credit transactions, what would be the average fee GlobalCard charges for a 10 EUR transaction?"
- "Which fee rules applied to Belles_cookbook_store in March 2023?"
- "If the rate of fee rule 384 changed to 1, how much would Belles_cookbook_store pay in January?"
- "According to the manual, what does ACI F mean?"

## Architecture

```mermaid
flowchart LR
    Q[Question] --> API[FastAPI POST /ask]
    API --> A[ask: retries + guardrails]
    A --> L[CodeAgent: gpt-oss-120b on Groq]
    L -->|writes Python that calls| T[Fee engine tools: tools.py]
    L -->|writes Python that calls| R[Manual search: rag.py]
    T --> D[(payments, shops, 1,000 fee rules)]
    R --> M[(manual.md: chunks + vectors)]
    E[eval.py: 26 questions] --> A
```

**The one idea:** the LLM plans, Python calculates. The LLM never does money arithmetic itself.

1. **Fee engine (`tools.py`)**: applies the 9 fee conditions to any payment
   (`fee = fixed_amount + rate * amount / 10000`, an empty rule condition means "applies to all").
   Every tool was checked against DABstep's official answers with no LLM involved
   (e.g. 34/34 fee IDs for March, 416/416 for task 1464).
2. **Agent (`agent.py`)**: a smolagents `CodeAgent` with 12 tools, a data guide, temperature 0 and at most
   8 steps. `ask()` adds retries and code-level guardrails (an empty answer becomes "Not Applicable",
   numpy values become plain Python).
3. **RAG (`rag.py`)**: the manual is split at headings into ~28 chunks, each labelled with its main section,
   embedded with model2vec (`minishlab/blink-8M`, 256 numbers per chunk). Search = cosine similarity plus a
   keyword bonus for codes like "ACI"; the top 3 chunks go to the agent.
4. **API (`app.py`)**: FastAPI `POST /ask`; pydantic rejects malformed requests (HTTP 422) before the agent runs.

| Tool | Answers |
| --- | --- |
| `fees_for_payment`, `rules_for_payment` | fees and fee rules for one payment |
| `fee_ids_for_merchant` | fee rules for a shop over a date range |
| `find_fee_rules`, `average_fee`, `mcc_code` | rules and average fee under stated conditions |
| `fee_delta` | change in fees if one rule's rate changed |
| `aci_what_if` | cost of fraudulent payments under another ACI |
| `fraud_rate_by`, `fraud_rate_for` | fraud rate (by euro volume) per group, or for one shop over a period |
| `shop_info` | a shop's account type, MCC and capture delay |
| `read_manual` | the 3 most relevant manual sections |

## How to run it

```bash
git clone https://github.com/codetekp/paylens
cd paylens
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
echo "GROQ_API_KEY=your_key_here" > .env    # free key from console.groq.com; .env is git-ignored
python download_data.py                      # DABstep data -> data/context/
python get_tasks.py                          # 10 official dev tasks -> data/tasks/
python gold.py                               # our 16 extra questions -> evals/ours.jsonl
python verify_tools.py                       # tools vs official answers, no LLM
python eval.py 0 5                           # evaluate questions 0-4 (run in batches)
python report.py                             # accuracy, latency, tokens and cost
uvicorn app:app --port 8001                  # API docs at http://127.0.0.1:8001/docs
```

Groq's free tier allows 8,000 tokens per minute and 200,000 per day, so `eval.py` waits 30 s between
questions and is run in batches of 5.

## Results

26 questions: the 10 official DABstep dev tasks, plus 16 of our own in DABstep's style. DABstep keeps the
answers to its other 450 tasks hidden, so the correct answers to our 16 were computed with separate pandas
code (`gold.py`), not with the agent's tools.

| Measure | Result (15 Dec 2026) |
| --- | --- |
| Accuracy, official DABstep tasks | 9 / 10 |
| Accuracy, our questions | 16 / 16 |
| **Accuracy, all 26** | **25 / 26 (96%)** |
| Median latency | 2.3 s per question |
| Average tokens | about 6,000 per question |
| Average cost (Groq paid prices) | about $0.002 per question |
| Average steps | 1.4 (max 8) |

How it got there: on the 10 official tasks, the first agent (3 tools) scored 3/10 and the verified tools
took it to 9/10. On the 26-question set, failure analysis found the agent giving up ("Not Applicable") when
no tool fitted; two new tools and a "compute it yourself with pandas" rule took it from 23/26 to 25/26 with
no regressions.

## What failed (honest notes)

- **Task 2697** (cheapest ACI for fraudulent payments): PayLens picks the same ACI as DABstep (E) but computes
  a different cost (41.66 vs 13.57). DABstep does not document how to combine fees when several rules match one
  payment; PayLens averages them.
- **Task 70** (a "high-fraud fine"): correct in the latest runs but wrong in earlier ones. Neither the data nor
  the manual defines a fine, so the answer is "Not Applicable"; the agent sometimes over-reaches. It is flaky,
  not fixed.
- **Format errors**: the LLM occasionally writes its answer as plain text instead of code (1 run in 52); the
  agent recovers, but those runs are slow and costly.
- **Slow outliers**: a few questions took 60-90 s, mostly waiting for Groq's per-minute token limit.
- **Overfitting risk**: fixes were made while looking at these same 26 questions, so the score is optimistic.
  The real test is DABstep's 450 hidden tasks.

## Project structure

| File | Purpose |
| --- | --- |
| `tools.py` | fee engine and analysis functions |
| `agent.py` | the 12 tools, data guide, model, agent, `ask()` and `ask_with_stats()` |
| `rag.py` | manual chunking, embeddings and search |
| `app.py` | FastAPI web API |
| `eval.py`, `report.py`, `compare.py` | evaluation in batches, results report, before/after comparison |
| `gold.py`, `evals/ours.jsonl` | our 16 extra questions and their independently computed answers |
| `verify_tools.py`, `verify_a.py`, `verify_bc.py` | tool checks against official answers, no LLM |
| `results/` | evaluation results (CSV) and the before/after table |

## What I learned

- Verify deterministic tools against ground truth before trusting an agent.
- Tool design beats prompting: labelled outputs, forgiving inputs and the right tools fixed more than prompt rules.
- Group failures by cause and fix the biggest group; re-run everything to catch regressions.
- Put guardrails in code, not only in prompts, and measure tokens and latency, not just accuracy.

## Next steps

Tests (pytest), CI with GitHub Actions, Docker, deployment, tracing, LLM-as-judge, prompt-injection checks,
and a RAG upgrade (BM25 + vector hybrid search, reranking, recall@3).

## Credits

DABstep benchmark and data by Adyen and Hugging Face (dataset licence CC-BY-4.0).
Agent framework: smolagents by Hugging Face. Model served by Groq.

## Tests

```bash
pip install pytest httpx
python -m pytest -v
```

10 tests cover the fee engine and the `/ask` API. The AI call is faked, so tests need no API key. Fee-engine tests are skipped automatically when the `data/` folder is missing (for example on GitHub Actions).

## Run with Docker

```bash
docker build -t paylens .
docker run -p 8001:8001 --env-file .env -v "$(pwd)/data:/app/data" paylens
```

The API key is passed at run time from `.env` and is never stored in the image.
