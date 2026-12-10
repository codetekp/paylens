import time
from agent import agent, DATA_GUIDE

q = "Which fee rules apply to the payment at row index 0, and what is the fee for each?"

for i in range(3):
    answer = "FAILED"
    for attempt in range(3):
        try:
            answer = agent.run(DATA_GUIDE + "\n\nQuestion: " + q)
            break
        except Exception as e:
            print("Attempt", attempt + 1, "failed:", e)
            time.sleep(10)
    print("RUN", i + 1, "ANSWER:", answer)
    time.sleep(30)
