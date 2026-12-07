import pandas as pd
df = pd.read_csv("data/context/payments.csv")
print(df.shape)
print(df.columns.tolist())
print(df.head(3))
