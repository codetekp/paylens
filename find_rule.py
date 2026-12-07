import pandas as pd

fees = pd.read_json("data/context/fees.json")
print("All rules:", len(fees))

step1 = fees[fees["card_scheme"] == "NexPay"]
print("Rules for NexPay:", len(step1))

step2 = step1[step1["is_credit"].isna() | (step1["is_credit"] == 0)]
print("NexPay rules that allow debit:", len(step2))

step3 = step2[step2["intracountry"].isna() | (step2["intracountry"] == 0)]
print("...that allow international:", len(step3))

def fits(rule_list, value):
    if not isinstance(rule_list, list) or len(rule_list) == 0:
        return True
    return value in rule_list

step4 = step3[step3["aci"].apply(lambda x: fits(x, "F"))]
print("...that allow ACI F:", len(step4))

step5 = step4[step4["account_type"].apply(lambda x: fits(x, "F"))]
print("...that allow shop type F:", len(step5))

step6 = step5[step5["merchant_category_code"].apply(lambda x: fits(x, 7997))]
print("...that allow category 7997:", len(step6))

step7 = step6[step6["capture_delay"].isna() | (step6["capture_delay"] == "manual")]
print("...that allow manual capture:", len(step7))

print(step7[["ID", "monthly_volume", "monthly_fraud_level", "fixed_amount", "rate"]])

print("Category lists of the 14 rules left at step5:")
print(step5["merchant_category_code"])

print("Rules in ALL 1000 that allow 7997:", fees["merchant_category_code"].apply(lambda x: fits(x, 7997)).sum())
