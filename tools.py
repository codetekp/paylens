import pandas as pd

shops = pd.read_json("data/context/merchant_data.json")
fees = pd.read_json("data/context/fees.json")
payments = pd.read_csv("data/context/payments.csv")

def fee(fixed_amount, rate, amount):
    return fixed_amount+rate*amount/10000


def get_shop(name):
    return shops[shops["merchant"]==name].iloc[0]

def fits(rule_list, value):
    if not isinstance(rule_list, list) or len(rule_list) == 0:
        return True
    return value in rule_list

def delay_group(value):
    if value in ["manual", "immediate"]:
        return value
    days = int(value)
    if days < 3:
        return 	"<3"
    if days <= 5:
        return  "3-5"
    return ">5"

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

    # 4. rule allows this payment's ACI
    r = r[r["aci"].apply(lambda x: fits(x, payment["aci"]))]

    # 5. rule allows this shop's type
    r = r[r["account_type"].apply(lambda x: fits(x, shop["account_type"]))]

    # 6. rule allows this shop's category
    r = r[r["merchant_category_code"].apply(lambda x: fits(x,shop["merchant_category_code"]))]

    # 7. rule allows this shop's capture delay
    r = r[r["capture_delay"].isna() | (r["capture_delay"] == delay_group(shop["capture_delay"]))]
    return r
 

print(fee(0.1, 19, 100))
print(get_shop("Crossfit_Hanna"))
print(len(matching_rules(payments.iloc[0])))
print(delay_group("1"))
print(delay_group("7"))
print(delay_group("manual"))
