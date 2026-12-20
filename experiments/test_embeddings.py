
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

model = SentenceTransformer("all-MiniLM-L6-v2")

sentences = [
    "AssertionError: expected 8 but received 2",
    "The test expected 8 but got 2",
    "ModuleNotFoundError: No module named requests"
]

embeddings = model.encode(sentences)

similarity = cosine_similarity(embeddings)

print("\nSimilarity matrix:\n")

for row in similarity:
    print([round(value, 3) for value in row])

print("\nComparison:")
print("Sentence 1 vs Sentence 2:", round(similarity[0][1], 3))
print("Sentence 1 vs Sentence 3:", round(similarity[0][2], 3))
