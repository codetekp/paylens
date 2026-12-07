import pandas as pd

payments = pd.read_csv("data/context/payments.csv")
print(payments.iloc[0])
