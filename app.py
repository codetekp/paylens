from fastapi import FastAPI
from pydantic import BaseModel

from agent import ask

app = FastAPI(title="PayLens", description="AI payments analyst on Adyen's DABstep data")


class Question(BaseModel):
    question: str


@app.get("/")
def home():
    return {"status": "PayLens is running"}


@app.post("/ask")
def ask_endpoint(body: Question):
    answer = ask(body.question)
    return {"question": body.question, "answer": answer}
