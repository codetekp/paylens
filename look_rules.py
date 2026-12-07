import pandas as pd

fees = pd.read_json("data/context/fees.json")
print(fees.shape)
print(fees.columns.tolist())
print(fees.iloc[0])

shops = pd.read_json("data/context/merchant_data.json")
print(shops.shape)
print(shops.iloc[0])
