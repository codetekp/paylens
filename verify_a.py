import pandas as pd
import tools

tasks = pd.read_json("data/tasks/dev.jsonl", lines=True)
answer = {}
for _, t in tasks.iterrows():
    answer[t["task_id"]] = str(t["answer"])


def as_set(text):
    s = set()
    for x in text.split(","):
        s.add(int(x.strip()))
    return s


ids = tools.find_rule_ids(account_type="R", aci="B")
print("1464:", len(ids), "rules | matches:", set(ids) == as_set(answer[1464]))

print("1273:", tools.average_fee(10, card_scheme="GlobalCard", is_credit=True),
      "| expected", answer[1273])

code = tools.mcc_code("Eating Places and Restaurants")
print("MCC code:", code)
print("1305:", tools.average_fee(10, card_scheme="GlobalCard", account_type="H", mcc=code),
      "| expected", answer[1305])
