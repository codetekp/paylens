import pandas as pd
p = pd.read_csv("data/context/payments.csv")

print(len(p))                                                  # Q1
print(round(p["has_fraudulent_dispute"].mean() * 100, 2))      # Q2
print(p.groupby("merchant")["eur_amount"].sum().idxmax())      # Q3
print(p["card_scheme"].value_counts().idxmax())                # Q4
