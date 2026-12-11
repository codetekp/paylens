import pandas as pd
import tools

tasks = pd.read_json("data/tasks/dev.jsonl", lines=True)
answer = {}
for _, t in tasks.iterrows():
    answer[t["task_id"]] = str(t["answer"])

d = tools.fee_delta("Belles_cookbook_store", 1, 31, 384, 1)
print("1871:", d, "| expected", answer[1871])
print("1871 matches:", abs(d - float(answer[1871])) < 1e-6)

print()
for aci in ["A", "B", "C", "D", "E", "F", "G"]:
    print("ACI", aci, "->", tools.aci_what_if("Belles_cookbook_store", 1, 31, aci))
print("2697 expected:", answer[2697])
