# PayLens — an AI payments analyst on Adyen's DABstep benchmark

PayLens answers plain-English questions about card payments, fee rules and a merchant manual.
The LLM plans and calls tools, deterministic Python does every money calculation, RAG finds the
right manual pages, and an eval measures how often it is right.

> Prototype built in December 2026 to learn agent design, RAG and evals. It runs on the public
> DABstep benchmark data (Adyen + Hugging Face), not on live merchant data.

## Why

Every card payment costs the shop a fee, and the fee depends on many rules: card scheme,
credit or debit, ACI, account type, MCC, capture delay, monthly volume and monthly fraud level.
Merchants and analysts spend real time answering questions like "why did my fees change?".
PayLens is a small, measurable version of an AI payments analyst.

## Architecture

```mermaid
flowchart LR
    Q[Question] --> API[FastAPI POST /ask]
    API --> A[CodeAgent: gpt-oss-120b on Groq]
    A -->|calls| T[Fee engine tools: tools.py]
    A -->|calls| R[Manual search: rag.py]
    T --> D[(payments, shops, 1,000 fee rules)]
    R --> M[(manual.md)]
    A --> G[Answer + code guardrails]
```

## How it works

1. **Fee engine (`tools.py`)** — applies the 9 fee conditions to any payment and computes
   `fee = fixed_amount + rate * amount / 10000`. Verified against DABstep's official answers
   with no LLM involved (all 34 fee IDs for a full month match).
2. **Agent (`agent.py`)** — a smolagents `CodeAgent` that plans, writes Python and calls 10 tools.
   `ask()` adds retries, a code guardrail (empty answers become "Not Applicable") and JSON-safe output.
3. **RAG (`rag.py`)** — the manual is split into 28 heading-based chunks, each labelled with its
   main section (contextual chunk headers), embedded with model2vec (`minishlab/blink-8M`, 256 dims).
   Search = cosine similarity + a keyword bonus for codes like ACI (hybrid search), top 3 chunks.
4. **API (`app.py`)** — FastAPI `POST /ask`; pydantic rejects malformed requests (422) before the agent runs.

| Tool | Answers |
| --- | --- |
| `fees_for_payment`, `rules_for_payment` | fees and fee rules for one payment |
| `fee_ids_for_merchant` | fee rules for a merchant over a date range |
| `find_fee_rules`, `average_fee`, `mcc_code` | rules and average fee under given conditions |
| `fee_delta` | change in fees if a rule's rate changed |
| `aci_what_if` | cost of fraudulent payments under another ACI |
| `fraud_rate_by` | fraud rate (by euro volume) per country, merchant or card |
| `read_manual` | the 3 most relevant manual sections |

## Evaluation

`eval.py` runs the 10 DABstep **dev** tasks (the ones with public answers) and marks them:
numbers within 1e-6, lists compared as sets, text exact (case-insensitive).

| Task | Level | Baseline (3 tools) | Final (10 verified tools) |
| --- | --- | --- | --- |
| 5 | easy | ✅ | ✅ |
| 49 | easy | ❌ | ✅ |
| 70 | easy | ❌ | ❌ |
| 1273 | hard | ❌ | ✅ |
| 1305 | hard | ❌ | ✅ |
| 1464 | hard | ❌ | ✅ |
| 1681 | hard | ✅ | ✅ |
| 1753 | hard | ✅ | ✅ |
| 1871 | hard | ❌ | ✅ |
| 2697 | hard | ❌ | ❌ right ACI, different cost |
| **Total** | | **3/10** | **8/10** |

**Tool verification (no LLM):** fee IDs for tasks 1681 (10/10), 1753 (34/34) and 1464 (416/416);
average fees for 1273 and 1305; fee delta for 1871 and fraud ranking for 49 all match the official answers.

**Efficiency:** fixing a prompt/format conflict and adding section labels to chunks cut the tokens
for three manual questions from about 56,000 to about 17,600 (3x), with every answer still correct.

**Honest notes**
- The fixes were tuned on the same 10 dev tasks, so this score is optimistic; the real test is
  DABstep's 450 hidden tasks.
- Task 2697: PayLens picks the same ACI as DABstep (E) but computes a different cost (41.66 vs 13.57);
  DABstep does not document how to combine fees when several rules match one payment.
- Task 70: the agent answers "yes" about a high-fraud fine, but neither the data nor the manual defines a fine, so the official answer is "Not Applicable". Prompt rules alone did not stop this over-reach.
- Groq's free tier (8,000 tokens/minute, 200,000/day) limits how often the eval can run.

## Project structure

| File | Purpose |
| --- | --- |
| `download_data.py`, `get_tasks.py` | download the DABstep data and dev tasks |
| `tools.py` | fee engine and analysis functions |
| `agent.py` | agent, tools, guide and `ask()` |
| `rag.py` | manual chunking, embeddings and search |
| `app.py` | FastAPI web API |
| `eval.py` | automatic evaluation |
| `check.py`, `verify_tools.py`, `verify_a.py`, `verify_bc.py` | checks against trusted answers |
| `baseline_*.csv`, `eval_results_*.csv` | evaluation results |

## Run it yourself

```bash
git clone https://github.com/codetekp/paylens
cd paylens
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
echo "GROQ_API_KEY=your_key_here" > .env      # free key from console.groq.com
python download_data.py                         # DABstep data -> data/context/
python get_tasks.py                             # dev tasks -> data/tasks/
python verify_a.py                              # tools vs official answers, no LLM
python eval.py 0 5                              # evaluate tasks 0-4
uvicorn app:app --port 8001                     # API docs at http://127.0.0.1:8001/docs
```

## What I learned

- Verify deterministic tools against ground truth before trusting an agent.
- Tool design beats prompting: labelled outputs took one task from 1/3 to 3/3 runs correct;
  forgiving inputs stopped the agent's empty arguments from breaking filters.
- Measure tokens, not just accuracy: two small fixes made the agent 3x cheaper.
- Put guardrails in code, not only in prompts.

## Limitations and next steps

- Reads CSV files, has no login, and only answers questions (no actions such as refunds).
- Retrieval can still miss the best section for vague questions.
- Planned: Docker, automated tests, tracing, deployment.

## Credits

DABstep benchmark and data by Adyen and Hugging Face (dataset licence CC-BY-4.0).
Agent framework: smolagents by Hugging Face. Model served by Groq.

## Eval v2 (14-15 Dec): 26 questions

10 official DABstep dev tasks + 16 of our own in DABstep style (answers computed with separate pandas code; DABstep's other 450 answers are hidden). Fix 1 = shop_info + fraud_rate_for tools and a compute-it-yourself rule.

| Measure | Before fix 1 | After fix 1 |
| --- | --- | --- |
| Accuracy (all 26) | 23/26 | 25/26 |
| Accuracy (official) | 9/10 | 9/10 |
| Accuracy (ours) | 14/16 | 16/16 |
| Median latency (s) | 2.1 | 2.3 |
| Slowest question (s) | 91.5 | 74.2 |
| Avg tokens / question | 6032 | 6045 |
| Avg steps | 1.38 | 1.38 |
| Total cost (USD) | 0.0562 | 0.0549 |
