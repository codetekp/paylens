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

def month_of(day):
    ends = [31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334, 365]
    for i in range(12):
        if day <= ends[i]:
            return i + 1


payments["month"] = payments["day_of_year"].apply(month_of)

def monthly_stats(merchant, month):
    m = payments[(payments["merchant"] == merchant) & (payments["month"] == month)]
    volume = m["eur_amount"].sum()
    fraud_volume = m[m["has_fraudulent_dispute"]]["eur_amount"].sum()
    fraud_pct = fraud_volume / volume * 100
    return volume, fraud_pct

def to_number(text):
    text = text.replace("%", "")
    if text.endswith("k"):
        return float(text[:-1]) * 1000
    if text.endswith("m"):
        return float(text[:-1]) * 1000000
    return float(text)


def in_range(rule_text, value):
    if pd.isna(rule_text):
        return True
    if rule_text.startswith("<"):
        return value < to_number(rule_text[1:])
    if rule_text.startswith(">"):
        return value > to_number(rule_text[1:])
    low, high = rule_text.split("-")
    return to_number(low) <= value <= to_number(high)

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
    r = r[r["aci"].apply(lambda x: fits(x, payment["aci"])).astype(bool)]

    # 5. rule allows this shop's type
    r = r[r["account_type"].apply(lambda x: fits(x, shop["account_type"])).astype(bool)]

    # 6. rule allows this shop's category
    r = r[r["merchant_category_code"].apply(lambda x: fits(x, shop["merchant_category_code"])).astype(bool)]

    # 7. rule allows this shop's capture delay
    r = r[r["capture_delay"].isna() | (r["capture_delay"] == delay_group(shop["capture_delay"]))]

    # 8 and 9. the shop's monthly volume and fraud level
    month = month_of(payment["day_of_year"])
    volume, fraud_pct = monthly_stats(payment["merchant"], month)
    r = r[r["monthly_volume"].apply(lambda x: in_range(x, volume)).astype(bool)]
    r = r[r["monthly_fraud_level"].apply(lambda x: in_range(x, fraud_pct)).astype(bool)]

    return r

def payment_fees(payment):
    rules = matching_rules(payment)
    result = {}
    for _, rule in rules.iterrows():
        result[rule["ID"]] = round(fee(rule["fixed_amount"], rule["rate"], payment["eur_amount"]), 2)
    return result

def fee_ids_for_merchant(merchant, first_day, last_day):
    p = payments[(payments["merchant"] == merchant)
                 & (payments["day_of_year"] >= first_day)
                 & (payments["day_of_year"] <= last_day)]
    p = p.drop_duplicates(subset=["card_scheme", "is_credit", "aci",
                                  "issuing_country", "acquirer_country", "month"])
    ids = set()
    for _, payment in p.iterrows():
        for rule_id in matching_rules(payment)["ID"]:
            ids.add(int(rule_id))
    return sorted(ids)
mccs = pd.read_csv("data/context/merchant_category_codes.csv")


def mcc_code(description):
    row = mccs[mccs["description"] == description]
    if len(row) == 0:
        return None
    return int(row.iloc[0]["mcc"])


def find_rule_ids(card_scheme=None, is_credit=None, account_type=None, mcc=None, aci=None):
    r = fees
    if card_scheme:
        r = r[r["card_scheme"] == card_scheme]
    if is_credit in (True, False):
        r = r[r["is_credit"].isna() | (r["is_credit"] == is_credit)]
    if account_type:
        r = r[r["account_type"].apply(lambda x: fits(x, account_type)).astype(bool)]
    if mcc:
        r = r[r["merchant_category_code"].apply(lambda x: fits(x, mcc)).astype(bool)]
    if aci:
        r = r[r["aci"].apply(lambda x: fits(x, aci)).astype(bool)]
    return r["ID"].tolist()


def average_fee(amount, card_scheme=None, is_credit=None, account_type=None, mcc=None, aci=None):
    ids = find_rule_ids(card_scheme, is_credit, account_type, mcc, aci)
    if len(ids) == 0:
        return None
    r = fees[fees["ID"].isin(ids)]
    return round((r["fixed_amount"] + r["rate"] * amount / 10000).mean(), 6)

GROUP_COLS = ["card_scheme", "is_credit", "aci", "issuing_country", "acquirer_country", "month"]


def merchant_payments(merchant, first_day, last_day):
    return payments[(payments["merchant"] == merchant)
                    & (payments["day_of_year"] >= first_day)
                    & (payments["day_of_year"] <= last_day)]


def fee_delta(merchant, first_day, last_day, rule_id, new_rate):
    p = merchant_payments(merchant, first_day, last_day)
    old_rate = fees[fees["ID"] == rule_id].iloc[0]["rate"]
    affected_amount = 0.0
    for _, group in p.groupby(GROUP_COLS):
        if rule_id in matching_rules(group.iloc[0])["ID"].values:
            affected_amount += group["eur_amount"].sum()
    return (new_rate - old_rate) * affected_amount / 10000


def aci_what_if(merchant, first_day, last_day, new_aci):
    p = merchant_payments(merchant, first_day, last_day)
    p = p[p["has_fraudulent_dispute"]]
    total = 0.0
    for _, group in p.groupby(GROUP_COLS):
        payment = group.iloc[0].copy()
        payment["aci"] = new_aci
        r = matching_rules(payment)
        if len(r) == 0:
            continue
        total += len(group) * r["fixed_amount"].mean() + r["rate"].mean() * group["eur_amount"].sum() / 10000
    return round(total, 2)

def fraud_rate_by(column):
    fraud = payments[payments["has_fraudulent_dispute"]].groupby(column)["eur_amount"].sum()
    total = payments.groupby(column)["eur_amount"].sum()
    rate = (fraud / total * 100).fillna(0).sort_values(ascending=False)
    return rate.round(4).to_dict()
def shop_info(merchant):
    rows = shops[shops["merchant"] == merchant]
    if len(rows) == 0:
        return None
    info = {}
    for key, value in rows.iloc[0].to_dict().items():
        info[key] = value.item() if hasattr(value, "item") else value
    return info


def fraud_rate_for(merchant, first_day, last_day):
    p = merchant_payments(merchant, first_day, last_day)
    if len(p) == 0:
        return None
    rate = p.loc[p["has_fraudulent_dispute"], "eur_amount"].sum() / p["eur_amount"].sum() * 100
    return round(float(rate), 4)


if __name__ == "__main__":
    print(fee(0.1, 19, 100))
    print(len(matching_rules(payments.iloc[0])))
    print(payment_fees(payments.iloc[2]))
