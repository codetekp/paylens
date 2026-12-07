from huggingface_hub import snapshot_download
snapshot_download(repo_id="adyen/DABstep", repo_type="dataset",
                  allow_patterns="data/context/*", local_dir=".")
print("done")
