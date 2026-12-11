import re
import numpy as np
from model2vec import StaticModel

text = open("data/context/manual.md", encoding="utf-8").read()
lines = text.split("\n")

chunks = []
current = []
for line in lines:
    words_so_far = len(" ".join(current).split())
    if line.startswith("#") and words_so_far >= 20:
        chunks.append("\n".join(current))
        current = []
    current.append(line)
chunks.append("\n".join(current))
chunks = chunks[1:]

section = ""
for i in range(len(chunks)):
    first_line = chunks[i].split("\n")[0]
    if re.match(r"#+\s*\d+\.\s", first_line):
        section = first_line.strip("# ")
    else:
        chunks[i] = chunks[i] + "\n(Part of section: " + section + ")"

model = StaticModel.from_pretrained("minishlab/blink-8M")
chunk_vectors = model.encode(chunks)


def similarity(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))


def search_manual(question, k=2):
    q = model.encode([question])[0]
    codes = []
    for word in question.replace("?", "").split():
        if word.isupper() and len(word) >= 2:
            codes.append(word)
    pairs = []
    for i in range(len(chunks)):
        score = similarity(q, chunk_vectors[i])
        heading = chunks[i].split("\n")[0]
        for code in codes:
            if code in heading:
                score = score + 0.3
        pairs.append((score, i))
    pairs.sort(reverse=True)
    result = []
    for score, i in pairs[:k]:
        result.append(chunks[i])
    return result


if __name__ == "__main__":
    questions = [
        "What does ACI mean?",
        "How can a merchant reduce fraud-related fees?",
        "How can I pay lower fees?",
        "Reducing Fraud-Related Fees",
    ]
    for q in questions:
        print("QUESTION:", q)
        for c in search_manual(q, k=3):
            print("   ->", c.split("\n")[0])
        print()
