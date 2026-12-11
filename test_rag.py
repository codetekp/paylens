import time
from agent import agent, DATA_GUIDE

questions = [
    "According to the manual, what does ACI 'F' mean?",
    "According to the manual, how can a merchant reduce fraud-related fees? Answer in 2 sentences.",
    "Which fee rules apply to the payment at row index 2, and what is the fee for each?",
]

for q in questions:
    answer = "FAILED"
    for attempt in range(3):
        try:
            answer = agent.run(DATA_GUIDE + "\n\nQuestion: " + q)
            break
        except Exception as e:
            print("Attempt", attempt + 1, "failed:", e)
            time.sleep(10)
    print("QUESTION:", q)
    print("ANSWER:", answer)
    print("-" * 40)
    time.sleep(30)
