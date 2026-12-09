import pandas as pd

payments = pd.read_csv("data/context/payments.csv")
shops = pd.read_json("data/context/merchant_data.json")

payment = payments.iloc[0]
shop = shops[shops["merchant"] == payment["merchant"]].iloc[0]

print("Payment shop: ", payment["merchant"])
print("Shop type:    ", shop["account_type"])
print("Shop category:", shop["merchant_category_code"])
print("Shop capture: ", shop["capture_delay"])
