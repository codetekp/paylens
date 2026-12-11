import os
import time
import numpy as np
from dotenv import load_dotenv
from smolagents import CodeAgent, OpenAIServerModel, tool

import tools
import rag

load_dotenv()


@tool
def fees_for_payment(payment_index: int) -> list:
    """Returns one item per matching fee rule, like [{'rule_id': 572, 'fee_eur': 0.12}].
    An empty list means no rule applies, so the answer is 'Not Applicable'.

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
    Use it for questions about rules, definitions or advice, for example what an ACI
    or account type means, or how a merchant can reduce fees.

    Args:
        question: The topic or question to look up in the manual.
    """
    return "\n\n---\n\n".join(rag.search_manual(question, k=3))


DATA_GUIDE = """You are PayLens, a payments data analyst.
Data files are in data/context/:
- payments.csv: one row per payment. Useful columns: merchant, card_scheme,
  eur_amount, is_credit, aci, issuing_country, acquirer_country,
  day_of_year (all in 2023), has_fraudulent_dispute, is_refused_by_adyen.
- merchant_data.json: one row per shop: merchant, account_type,
  merchant_category_code, capture_delay.
- fees.json: 1000 fee rules. fee = fixed_amount + rate * amount / 10000.
For fee questions, write Python code that calls fees_for_payment or rules_for_payment.
Payment numbers are row indexes counting from 0: payment 2 means row index 2.
Example code: fees = fees_for_payment(payment_index=2) then final_answer(fees)
If a tool returns an empty list [], call final_answer('Not Applicable').
Otherwise pass the tool result to final_answer exactly as it is.
For questions about rules, definitions or advice:
1. Call read_manual and print the result. Do not call final_answer in that same step.
2. If the text points to another section, call read_manual again with that section's title.
   Use read_manual at most 3 times per question.
3. Then write a short answer (1-2 sentences) in your own words, using only that text.
Never return the manual text itself as the answer.
Every step must contain real Python code between <code> and </code> tags.
Never use function calling.
If no fee rule applies, answer 'Not Applicable'. Never invent a number.
Give a short final answer."""

model = OpenAIServerModel(
    model_id="openai/gpt-oss-120b",
    api_base="https://api.groq.com/openai/v1",
    api_key=os.environ["GROQ_API_KEY"],
    client_kwargs={"max_retries": 10},
    temperature=0,
)

agent = CodeAgent(
    tools=[fees_for_payment, rules_for_payment, read_manual],
    model=model,
    additional_authorized_imports=["pandas"],
    max_steps=10,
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
