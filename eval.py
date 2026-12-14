import os
import sys
import time

import pandas as pd

from agent import ask_with_stats

# Groq price for gpt-oss-120b in US dollars per token (check console.groq.com/pricing)
PRICE_IN = 0.33 / 1_000_000
PRICE_OUT = 0.71 / 1_000_000

official = pd.read_json("data/tasks/dev.jsonl", lines=True)
official["source"] = "official"
ours = pd.read_json("evals/ours.jsonl", lines=True)
tasks = pd.concat([official, ours], ignore_index=True)

start = int(sys.argv[1])
end = int(sys.argv[2])


def to_text(answer):
    if isinstance(answer, list):
        parts = []
        for x in answer:
            parts.append(str(x))
        return ", ".join(parts)
    return str(answer)


def to_set(text):
    items = set()
    for x in text.split(","):
        items.add(x.strip())
    return items


def is_number(text):
    try:
        float(text)
        return True
    except ValueError:
        return False


def is_correct(got, expected):
    got = to_text(got).strip().lower()
    expected = str(expected).strip().lower()
    if is_number(got) and is_number(expected):
        return abs(float(got) - float(expected)) < 1e-6
    if "," in expected:
        return to_set(got) == to_set(expected)
    return got == expected


os.makedirs("results", exist_ok=True)
path = "results/run_" + str(start) + "_" + str(end) + ".csv"
rows = []
for _, t in tasks.iloc[start:end].iterrows():
    question = t["question"] + "\nAnswer format: " + t["guidelines"]
    got, seconds, tokens_in, tokens_out, steps = ask_with_stats(question)
    ok = is_correct(got, t["answer"])
    cost = tokens_in * PRICE_IN + tokens_out * PRICE_OUT
    print("TASK", t["task_id"], "|", t["source"], "|", t["level"], "|", "CORRECT" if ok else "WRONG",
          "|", seconds, "s |", tokens_in + tokens_out, "tokens |", steps, "steps")
    print("   expected:", t["answer"])
    print("   got:     ", to_text(got))
    rows.append({"task_id": t["task_id"], "source": t["source"], "level": t["level"],
                 "expected": t["answer"], "got": to_text(got), "correct": ok,
                 "seconds": seconds, "tokens_in": tokens_in, "tokens_out": tokens_out,
                 "steps": steps, "cost_usd": round(cost, 6)})
    pd.DataFrame(rows).to_csv(path, index=False)
    time.sleep(30)

results = pd.DataFrame(rows)
print("SCORE:", results["correct"].sum(), "/", len(results), "| saved", path)
