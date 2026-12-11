import pandas as pd
from huggingface_hub import hf_hub_download

hf_hub_download(
    repo_id="adyen/DABstep",
    repo_type="dataset",
    filename="data/tasks/dev.jsonl",
    local_dir=".",
)

tasks = pd.read_json("data/tasks/dev.jsonl", lines=True)
print("Columns:", tasks.columns.tolist())
print("Number of questions:", len(tasks))
print()
print(tasks.iloc[0])
