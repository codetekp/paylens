import glob

import pandas as pd

before = pd.read_csv("results/before_fix1.csv")
after = pd.concat([pd.read_csv(f) for f in glob.glob("results/run_*.csv")], ignore_index=True)
after = after.drop_duplicates(subset="task_id", keep="last")
for df in (before, after):
    df["tokens"] = df["tokens_in"] + df["tokens_out"]

keep = ["task_id", "correct", "seconds", "tokens", "steps", "cost_usd"]
m = before[["task_id", "source", "level"] + keep[1:]].merge(after[keep], on="task_id", suffixes=("_before", "_after"))


def change(row):
    if row["correct_after"] and not row["correct_before"]:
        return "FIXED"
    if row["correct_before"] and not row["correct_after"]:
        return "BROKE"
    return "same"


m["change"] = m.apply(change, axis=1)
print(m[["task_id", "source", "correct_before", "correct_after", "change",
         "steps_before", "steps_after", "tokens_before", "tokens_after"]].to_string(index=False))
print()

lines = ["| Measure | Before fix 1 | After fix 1 |", "| --- | --- | --- |"]


def row(name, b, a):
    print(f"{name:<22} {str(b):<16} {a}")
    lines.append(f"| {name} | {b} | {a} |")


row("Accuracy (all 26)", f"{m['correct_before'].sum()}/{len(m)}", f"{m['correct_after'].sum()}/{len(m)}")
for src in ["official", "ours"]:
    s = m[m["source"] == src]
    row("Accuracy (" + src + ")", f"{s['correct_before'].sum()}/{len(s)}", f"{s['correct_after'].sum()}/{len(s)}")
row("Median latency (s)", m["seconds_before"].median(), m["seconds_after"].median())
row("Slowest question (s)", m["seconds_before"].max(), m["seconds_after"].max())
row("Avg tokens / question", int(m["tokens_before"].mean()), int(m["tokens_after"].mean()))
row("Avg steps", round(m["steps_before"].mean(), 2), round(m["steps_after"].mean(), 2))
row("Total cost (USD)", round(m["cost_usd_before"].sum(), 4), round(m["cost_usd_after"].sum(), 4))

print()
print("Fixed:", m.loc[m["change"] == "FIXED", "task_id"].tolist())
print("Broke:", m.loc[m["change"] == "BROKE", "task_id"].tolist())
m.to_csv("results/before_after.csv", index=False)
open("results/before_after.md", "w").write("\n".join(lines) + "\n")
print("saved results/before_after.csv and results/before_after.md")
