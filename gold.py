import json
import pandas as pd

p = pd.read_csv("data/context/payments.csv")
shops = pd.read_json("data/context/merchant_data.json")
fees = pd.read_json("data/context/fees.json")
month = (pd.to_datetime("2023-01-01") + pd.to_timedelta(p["day_of_year"] - 1, unit="D")).dt.month

END = " If a question does not have a relevant or applicable answer for the task, please respond with 'Not Applicable'"
NUM = "Answer must be just a number." + END
DEC2 = "Answer must be just a number rounded to 2 decimals." + END
DEC6 = "Answer must be just a number expressed in EUR rounded to 6 decimals." + END
NAME = "Answer must be just the name." + END
CODE = "Answer must be just the country code." + END
LETTER = "Answer must be just the letter." + END


def applies(cell, value):
    if isinstance(cell, list):
        return len(cell) == 0 or value in cell
    return pd.isna(cell) or cell == value


def avg_fee(amount, **conds):
    r = fees
    for col, val in conds.items():
        r = r[r[col].apply(lambda c: applies(c, val)).astype(bool)]
    if len(r) == 0:
        return "Not Applicable"
    return round((r["fixed_amount"] + r["rate"] * amount / 10000).mean(), 6)


def shop(name, col):
    return shops.loc[shops["merchant"] == name, col].iloc[0]


def fraud_rate(rows):
    return rows.loc[rows["has_fraudulent_dispute"], "eur_amount"].sum() / rows["eur_amount"].sum() * 100


by_merchant = p.groupby("merchant")
fraud_by_merchant = p[p["has_fraudulent_dispute"]].groupby("merchant")["eur_amount"].sum() / by_merchant["eur_amount"].sum()
hanna = p["merchant"] == "Crossfit_Hanna"
belles_march = p[(p["merchant"] == "Belles_cookbook_store") & (month == 3)]

tasks = [
    (9001, "easy", "How many unique merchants are in the payments data?", int(p["merchant"].nunique()), NUM),
    (9002, "easy", "What is the average transaction amount (eur_amount) across all payments?", round(p["eur_amount"].mean(), 2), DEC2),
    (9003, "easy", "Which card_scheme has the highest total transaction volume (sum of eur_amount)?", p.groupby("card_scheme")["eur_amount"].sum().idxmax(), NAME),
    (9004, "easy", "What percentage of payments are made with credit cards?", round(p["is_credit"].mean() * 100, 2), DEC2),
    (9005, "easy", "Which ACI is used most often in the payments data?", p["aci"].value_counts().idxmax(), LETTER),
    (9006, "easy", "How many payments were refused by Adyen?", int(p["is_refused_by_adyen"].sum()), NUM),
    (9007, "easy", "Which issuing_country has the highest average transaction amount?", p.groupby("issuing_country")["eur_amount"].mean().idxmax(), CODE),
    (9008, "easy", "What is the merchant category code (MCC) of Golfclub_Baron_Friso?", int(shop("Golfclub_Baron_Friso", "merchant_category_code")), NUM),
    (9009, "easy", "What is the account type of Rafa_AI?", shop("Rafa_AI", "account_type"), LETTER),
    (9010, "hard", "Which merchant has the highest fraud rate, defined as fraudulent volume divided by total volume?", fraud_by_merchant.idxmax(), NAME),
    (9011, "hard", "In which month of 2023 (1-12) did Crossfit_Hanna have the highest total transaction volume?", int(p[hanna].groupby(month[hanna])["eur_amount"].sum().idxmax()), NUM),
    (9012, "hard", "What was the fraud rate (%) of Belles_cookbook_store in March 2023, defined as fraudulent volume divided by total volume?", round(fraud_rate(belles_march), 2), DEC2),
    (9013, "hard", "For credit transactions, what would be the average fee that the card scheme NexPay would charge for a transaction value of 100 EUR?", avg_fee(100, card_scheme="NexPay", is_credit=True), DEC6),
    (9014, "hard", "For account type R, what would be the average fee that the card scheme SwiftCharge would charge for a transaction value of 20 EUR?", avg_fee(20, card_scheme="SwiftCharge", account_type="R"), DEC6),
    (9015, "hard", "How many fee rules apply to account type H?", int(fees["account_type"].apply(lambda c: applies(c, "H")).sum()), NUM),
    (9016, "hard", "What would be the average fee that the card scheme VisaPlus would charge for a transaction value of 10 EUR?", avg_fee(10, card_scheme="VisaPlus"), DEC6),
]

with open("evals/ours.jsonl", "w") as f:
    for task_id, level, question, answer, guide in tasks:
        row = {"task_id": task_id, "question": question, "level": level,
               "answer": str(answer), "guidelines": guide, "source": "ours"}
        f.write(json.dumps(row) + "\n")
        print(task_id, level, "|", question, "->", answer)
print("saved", len(tasks), "tasks to evals/ours.jsonl")
