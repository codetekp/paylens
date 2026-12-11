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

if __name__ == "__main__":
    print(len(chunks))
    for c in chunks:
        print(len(c.split()), "|", c.split("\n")[0])
