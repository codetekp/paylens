import numpy as np
from model2vec import StaticModel

model = StaticModel.from_pretrained("minishlab/blink-8M")

sentences = [
    "How are payment fees calculated?",
    "Fees depend on the card scheme and the amount.",
    "Train your staff to spot fraud.",
]
vectors = model.encode(sentences)
print(vectors.shape)
print(vectors[0][:5])


def similarity(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))


print("question vs fees sentence :", similarity(vectors[0], vectors[1]))
print("question vs fraud sentence:", similarity(vectors[0], vectors[2]))
