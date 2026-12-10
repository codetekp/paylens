import pandas as pd

shops = pd.read_json("data/context/merchant_data.json")


def fee(fixed_amount, rate, amount):
    return fixed_amount+rate*amount/10000


def get_shop(name):
    return shops[shops["merchant"]==name].iloc[0]


print(fee(0.1, 19, 100))
print(get_shop("Crossfit_Hanna"))
