import os
import time
from dotenv import load_dotenv
from smolagents import CodeAgent, OpenAIServerModel, tool

import tools

load_dotenv()


@tool
def fees_for_payment(payment_index: int) -> dict:
    """Returns the fee in euros for every fee rule that matches one payment.
    An empty result means no rule applies, so the answer is 'Not Applicable'.

    Args:
        payment_index: Row number of the payment in payments.csv (0 is the first payment).
    """
    return tools.payment_fees(tools.payments.iloc[payment_index])


@tool
def rules_for_payment(payment_index: int) -> list:
    """Returns the IDs of all fee rules that match one payment.

    Args:
        payment_index: Row number of the payment in payments.csv (0 is the first payment).
    """
    return tools.matching_rules(tools.payments.iloc[payment_index])["ID"].tolist()


DATA_GUIDE = """You are PayLens, a payments data analyst.
Data files are in data/context/:
- payments.csv: one row per payment. Useful columns: merchant, card_scheme,
  eur_amount, is_credit, aci, issuing_country, acquirer_country,
  day_of_year (all in 2023), has_fraudulent_dispute, is_refused_by_adyen.
- merchant_data.json: one row per shop: merchant, account_type,
  merchant_category_code, capture_delay.
- fees.json: 1000 fee rules. fee = fixed_amount + rate * amount / 10000.
For fee questions, use the tools fees_for_payment and rules_for_payment.
If no fee rule applies, answer 'Not Applicable'. Never invent a number.
Give a short final answer."""

model = OpenAIServerModel(
    model_id="openai/gpt-oss-120b",
    api_base="https://api.groq.com/openai/v1",
    api_key=os.environ["GROQ_API_KEY"],
    client_kwargs={"max_retries": 10},
)

agent = CodeAgent(
    tools=[fees_for_payment, rules_for_payment],
    model=model,
    additional_authorized_imports=["pandas"],
    max_steps=6,
)

questions = [
    "How many payments are there in total?",
    "What percentage of payments have a fraudulent dispute? Round to 2 decimals.",
    "Which merchant received the highest total eur_amount?",
    "Which card_scheme is used most often?",
    "Which fee rules apply to payment number 2, and what is the fee for each?",
]

for q in questions:
    answer = agent.run(DATA_GUIDE + "\n\nQuestion: " + q)
    print("QUESTION:", q)
    print("ANSWER:", answer)
    print("-" * 40)
    time.sleep(30)
