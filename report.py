import glob
import os

import pandas as pd

files = sorted(glob.glob("results/run_*.csv"), key=os.path.getmtime)
r = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
r = r.drop_duplicates(subset="task_id", keep="last")
r["tokens"] = r["tokens_in"] + r["tokens_out"]

print(r[["task_id", "source", "level", "correct", "seconds", "tokens", "steps", "cost_usd"]].to_string(index=False))
print()
print("Questions:", len(r))
print("Accuracy: ", r["correct"].sum(), "/", len(r), "=", round(r["correct"].mean() * 100, 1), "%")
for col in ["source", "level"]:
    for name, g in r.groupby(col):
        print("   ", col, name, ":", g["correct"].sum(), "/", len(g))
print("Latency:   average", round(r["seconds"].mean(), 1), "s | median", r["seconds"].median(), "s | slowest", r["seconds"].max(), "s")
print("Tokens:    average", int(r["tokens"].mean()), "per question | total", int(r["tokens"].sum()))
print("Steps:     average", round(r["steps"].mean(), 1), "| max", r["steps"].max())
print("Cost:      total $", round(r["cost_usd"].sum(), 4), "| per question $", round(r["cost_usd"].mean(), 5))
r.to_csv("results/all_results.csv", index=False)
print("saved results/all_results.csv")
