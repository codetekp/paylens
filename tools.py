import pandas as pd

shops = pd.read_json("data/context/merchant_data.json")
fees = pd.read_json("data/context/fees.json")
payments = pd.read_csv("data/context/payments.csv")

def fee(fixed_amount, rate, amount):
    return fixed_amount+rate*amount/10000


def get_shop(name):
    return shops[shops["merchant"]==name].iloc[0]
def matching_rules(payment):
    shop = get_shop(payment["merchant"])
    r = fees

    # 1. same card company as the payment
    r = r[r["card_scheme"] == payment["card_scheme"]]

    # 2. rule allows this payment's card type (credit or debit)
    r = r[r["is_credit"].isna() | (r["is_credit"] == payment["is_credit"])]

    # 3. domestic or international
    domestic = payment["issuing_country"] == payment["acquirer_country"]
    r = r[r["intracountry"].isna() | (r["intracountry"] == domestic)]

    return r

print(fee(0.1, 19, 100))
print(get_shop("Crossfit_Hanna"))
print(len(matching_rules(payments.iloc[0])))
