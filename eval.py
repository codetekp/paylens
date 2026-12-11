import sys
import time
import pandas as pd
from agent import ask

tasks = pd.read_json("data/tasks/dev.jsonl", lines=True)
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


rows = []
for _, t in tasks.iloc[start:end].iterrows():
    question = t["question"] + "\nAnswer format: " + t["guidelines"]
    got = ask(question)
    ok = is_correct(got, t["answer"])
    print("TASK", t["task_id"], "|", t["level"], "|", "CORRECT" if ok else "WRONG")
    print("   expected:", t["answer"])
    print("   got:     ", to_text(got))
    rows.append({"task_id": t["task_id"], "level": t["level"],
                 "expected": t["answer"], "got": to_text(got), "correct": ok})
    time.sleep(30)

results = pd.DataFrame(rows)
results.to_csv("eval_results_" + str(start) + "_" + str(end) + ".csv", index=False)
print("SCORE:", results["correct"].sum(), "/", len(results))
