import os
import time
from typing import Optional

import numpy as np
from dotenv import load_dotenv
from smolagents import CodeAgent, OpenAIServerModel, tool

import tools
import rag

load_dotenv()


@tool
def fees_for_payment(payment_index: int) -> list:
    """Returns one item per matching fee rule for one payment, like [{'rule_id': 572, 'fee_eur': 0.12}].
    An empty list means no rule applies.

    Args:
        payment_index: Row index of the payment in payments.csv, counting from 0.
    """
    fees = tools.payment_fees(tools.payments.iloc[payment_index])
    result = []
    for rule_id, fee in fees.items():
        result.append({"rule_id": int(rule_id), "fee_eur": float(fee)})
    return result


@tool
def rules_for_payment(payment_index: int) -> list:
    """Returns the IDs of all fee rules that match one payment.

    Args:
        payment_index: Row index of the payment in payments.csv, counting from 0.
    """
    return tools.matching_rules(tools.payments.iloc[payment_index])["ID"].tolist()


@tool
def read_manual(question: str) -> str:
    """Searches the merchant manual and returns the 3 most relevant sections as text.
    Use it for questions about rules, definitions or advice.

    Args:
        question: The topic or question to look up in the manual.
    """
    return "\n\n---\n\n".join(rag.search_manual(question, k=3))


@tool
def fee_ids_for_merchant(merchant: str, first_day: int, last_day: int) -> list:
    """Returns the sorted IDs of all fee rules that apply to a merchant's payments between two days of 2023.

    Args:
        merchant: Merchant name, for example 'Belles_cookbook_store'.
        first_day: First day_of_year to include (1 = 1 January).
        last_day: Last day_of_year to include (365 = 31 December).
    """
    return tools.fee_ids_for_merchant(merchant, first_day, last_day)


@tool
def find_fee_rules(card_scheme: Optional[str] = None, is_credit: Optional[bool] = None,
                   account_type: Optional[str] = None, mcc: Optional[int] = None,
                   aci: Optional[str] = None) -> list:
    """Returns the IDs of fee rules that apply to the given conditions.
    Pass ONLY the conditions the question states; leave every other condition out.
    A rule with an empty value for a condition applies to every value.

    Args:
        card_scheme: Card scheme, for example 'GlobalCard'.
        is_credit: True for credit, False for debit. Leave out unless the question says credit or debit.
        account_type: Account type letter, for example 'R' or 'H'.
        mcc: Merchant category code number, for example 5812.
        aci: Authorization Characteristics Indicator letter, A to G.
    """
    return tools.find_rule_ids(card_scheme, is_credit, account_type, mcc, aci)


@tool
def average_fee(amount: float, card_scheme: Optional[str] = None, is_credit: Optional[bool] = None,
                account_type: Optional[str] = None, mcc: Optional[int] = None,
                aci: Optional[str] = None) -> float:
    """Returns the average fee in euros (6 decimals) over all fee rules that apply to the given
    conditions, for a transaction of the given amount. Returns None if no rule applies.
    Pass ONLY the conditions the question states; leave every other condition out.

    Args:
        amount: Transaction value in euros.
        card_scheme: Card scheme, for example 'GlobalCard'.
        is_credit: True for credit, False for debit. Leave out unless the question says credit or debit.
        account_type: Account type letter, for example 'R' or 'H'.
        mcc: Merchant category code number, for example 5812. Use mcc_code to find it.
        aci: Authorization Characteristics Indicator letter, A to G.
    """
    return tools.average_fee(amount, card_scheme, is_credit, account_type, mcc, aci)


@tool
def mcc_code(description: str) -> int:
    """Returns the merchant category code number for an MCC description, or None if not found.

    Args:
        description: MCC description, for example 'Eating Places and Restaurants'.
    """
    return tools.mcc_code(description)


@tool
def fee_delta(merchant: str, first_day: int, last_day: int, rule_id: int, new_rate: float) -> float:
    """Returns how much more (positive) or less (negative) a merchant would pay in fees between
    two days of 2023 if the rate (relative fee) of one fee rule changed to new_rate.

    Args:
        merchant: Merchant name, for example 'Belles_cookbook_store'.
        first_day: First day_of_year to include.
        last_day: Last day_of_year to include.
        rule_id: ID of the fee rule whose rate changes.
        new_rate: The new rate (relative fee) for that rule.
    """
    return tools.fee_delta(merchant, first_day, last_day, rule_id, new_rate)


@tool
def aci_what_if(merchant: str, first_day: int, last_day: int, new_aci: str) -> float:
    """Returns the total fees in euros (2 decimals) of a merchant's fraudulent payments between two
    days of 2023 if those payments used the given ACI instead. Call it for each ACI from A to G
    and pick the lowest.

    Args:
        merchant: Merchant name, for example 'Belles_cookbook_store'.
        first_day: First day_of_year to include.
        last_day: Last day_of_year to include.
        new_aci: The ACI letter to test, A to G.
    """
    return tools.aci_what_if(merchant, first_day, last_day, new_aci)


@tool
def fraud_rate_by(column: str) -> dict:
    """Returns the fraud rate in % for each value of a payments.csv column, highest first.
    Fraud rate = fraudulent volume in euros / total volume in euros, as the manual defines it.

    Args:
        column: Column to group by, for example 'ip_country' or 'issuing_country'.
    """
    return tools.fraud_rate_by(column)


@tool
def shop_info(merchant: str) -> dict:
    """Returns one shop's details from merchant_data.json: account_type, merchant_category_code,
    capture_delay and the other columns. Returns None if the shop does not exist.

    Args:
        merchant: Merchant name, for example 'Rafa_AI'.
    """
    return tools.shop_info(merchant)


@tool
def fraud_rate_for(merchant: str, first_day: int, last_day: int) -> float:
    """Returns one merchant's fraud rate in % (fraudulent volume in euros / total volume) between
    two days of 2023. Returns None if the merchant has no payments in that period.

    Args:
        merchant: Merchant name, for example 'Belles_cookbook_store'.
        first_day: First day_of_year to include (1 = 1 January).
        last_day: Last day_of_year to include.
    """
    return tools.fraud_rate_for(merchant, first_day, last_day)


DATA_GUIDE = """You are PayLens, a payments data analyst.
Data files are in data/context/:
- payments.csv: one row per payment. Columns include merchant, card_scheme, eur_amount,
  is_credit, aci, ip_country, issuing_country, acquirer_country, day_of_year (all in 2023),
  has_fraudulent_dispute, is_refused_by_adyen.
- merchant_data.json: one row per shop: merchant, account_type, merchant_category_code, capture_delay.
- fees.json: 1000 fee rules with column ID. fee = fixed_amount + rate * amount / 10000.
  In a rule, an empty list or empty value means the rule applies to all values.
- merchant_category_codes.csv: MCC codes and their descriptions.

Always prefer the tools over writing your own logic:
- Fee rule IDs for conditions (card scheme, credit, account type, MCC, ACI): find_fee_rules.
- Average fee for an amount under conditions: average_fee. Turn an MCC description into a code with mcc_code first.
- Fee rule IDs for a merchant over a period: fee_ids_for_merchant.
- Change in fees if a rule's rate changed: fee_delta.
- Cheapest ACI for a merchant's fraudulent payments: call aci_what_if for each ACI A to G, pick the lowest, answer as ACI:cost.
- Fraud rates: fraud_rate_by. Fraud rate means fraudulent volume in euros divided by total volume, not a count.
- A shop's details (account type, MCC, capture delay): shop_info.
- Fraud rate of one merchant over a period of days: fraud_rate_for.
- Fees for one payment: fees_for_payment or rules_for_payment. Payment numbers are row indexes counting from 0.
When you call a tool, pass ONLY the conditions the question states. Leave every other condition out:
never pass empty values, and never add a condition (such as is_credit) the question does not mention.
Days are day_of_year in 2023: January = 1-31, February = 32-59, March = 60-90, April = 91-120,
May = 121-151, June = 152-181, July = 182-212, August = 213-243, September = 244-273,
October = 274-304, November = 305-334, December = 335-365.

For questions about rules, definitions or advice:
1. Call read_manual and print the result. Do not call final_answer in that same step.
2. If the text points to another section, call read_manual again (at most 3 times per question).
3. Then answer in 1-2 sentences in your own words, using only that text.
If a question asks about something that neither the data nor the manual defines (for example fines
or penalties), answer 'Not Applicable'.
If no tool fits the question, load the files in data/context/ with pandas and compute the answer yourself.
Answer 'Not Applicable' only when the data and the manual really do not contain the answer.
Never invent a number. If a tool returns an empty list or None, answer 'Not Applicable'.
Follow the 'Answer format' in the question exactly.
Every step must contain real Python code in a ```python code block.
To give your answer, call final_answer(...) inside that code block. Never write the answer as plain text.
For list answers, pass the list from the tool straight to final_answer, for example: ids = find_fee_rules(...) then final_answer(ids). Never type a list yourself.
Never use function calling."""

model = OpenAIServerModel(
    model_id="openai/gpt-oss-120b",
    api_base="https://api.groq.com/openai/v1",
    api_key=os.environ["GROQ_API_KEY"],
    client_kwargs={"max_retries": 10},
    temperature=0,
)

agent = CodeAgent(
    tools=[fees_for_payment, rules_for_payment, read_manual, fee_ids_for_merchant,
           find_fee_rules, average_fee, mcc_code, fee_delta, aci_what_if, fraud_rate_by,
           shop_info, fraud_rate_for],
    model=model,
    additional_authorized_imports=["pandas"],
    max_steps=8,
    code_block_tags="markdown",
)


def ask(question):
    answer = "FAILED"
    for attempt in range(3):
        try:
            answer = agent.run(DATA_GUIDE + "\n\nQuestion: " + question)
            break
        except Exception as e:
            print("Attempt", attempt + 1, "failed:", e)
            time.sleep(10)
    if isinstance(answer, np.generic):
        answer = answer.item()
    if isinstance(answer, np.ndarray):
        answer = answer.tolist()
    if answer is None or answer == "" or (isinstance(answer, list) and len(answer) == 0):
        answer = "Not Applicable"
    if not isinstance(answer, (str, int, float, bool, list, dict)):
        answer = str(answer)
    return answer


questions = [
    "How many payments are there in total?",
    "What percentage of payments have a fraudulent dispute? Round to 2 decimals.",
    "Which merchant received the highest total eur_amount?",
    "Which card_scheme is used most often?",
    "Which fee rules apply to the payment at row index 2, and what is the fee for each?",
]

if __name__ == "__main__":
    for q in questions:
        print("QUESTION:", q)
        print("ANSWER:", ask(q))
        print("-" * 40)
        time.sleep(30)


def ask_with_stats(question):
    start = time.time()
    answer = ask(question)
    seconds = round(time.time() - start, 1)
    usage = agent.monitor.get_total_token_counts()
    if isinstance(usage, dict):
        tokens_in = usage.get("input", 0)
        tokens_out = usage.get("output", 0)
    else:
        tokens_in = usage.input_tokens
        tokens_out = usage.output_tokens
    steps = 0
    for s in agent.memory.steps:
        if type(s).__name__ == "ActionStep":
            steps += 1
    return answer, seconds, tokens_in, tokens_out, steps
