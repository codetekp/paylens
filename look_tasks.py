import pandas as pd

tasks = pd.read_json("data/tasks/dev.jsonl", lines=True)

for _, t in tasks.iterrows():
    print("TASK", t["task_id"], "|", t["level"])
    print("Q:", t["question"])
    print("FORMAT:", t["guidelines"])
    print("ANSWER:", t["answer"])
    print("-" * 40)
