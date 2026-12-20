
import os
from pathlib import Path

# Set CODEGUARD_DISABLE_RAG=1 on cloud deployments.
RAG_DISABLED = os.getenv("CODEGUARD_DISABLE_RAG", "0") == "1"

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "data" / "chroma_db"

embedding_model = None
client = None
collection = None


def initialize_rag():
    global embedding_model, client, collection

    if RAG_DISABLED:
        return False

    if collection is not None:
        return True

    import chromadb
    from sentence_transformers import SentenceTransformer

    DB_PATH.mkdir(parents=True, exist_ok=True)

    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

    client = chromadb.PersistentClient(path=str(DB_PATH))

    collection = client.get_or_create_collection(
        name="failure_knowledge"
    )

    return True


def add_failure_examples():

    if not initialize_rag():
        print("RAG is disabled in cloud mode.")
        return

    failures = [
        {
            "id": "failure_1",
            "error": "AssertionError expected 8 but received 2",
            "cause": "The addition function may be using subtraction instead of addition.",
            "fix": "Check the arithmetic operator in the function."
        },
        {
            "id": "failure_2",
            "error": "ModuleNotFoundError No module named requests",
            "cause": "The required Python package is missing from the environment.",
            "fix": "Add requests to requirements.txt and install the dependencies."
        },
        {
            "id": "failure_3",
            "error": "ZeroDivisionError division by zero",
            "cause": "The program attempted to divide a number by zero.",
            "fix": "Validate the denominator before performing division."
        }
    ]

    for failure in failures:

        embedding = embedding_model.encode(
            failure["error"]
        ).tolist()

        collection.upsert(
            ids=[failure["id"]],
            embeddings=[embedding],
            documents=[failure["error"]],
            metadatas=[{
                "cause": failure["cause"],
                "fix": failure["fix"]
            }]
        )

    print("Failure examples stored successfully.")


def search_similar_failures(query, n_results=2):

    if not initialize_rag():
        return []

    count = collection.count()

    if count == 0:
        return []

    query_embedding = embedding_model.encode(query).tolist()

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(n_results, count)
    )

    similar_failures = []

    for i in range(len(results["ids"][0])):

        similar_failures.append({
            "error": results["documents"][0][i],
            "cause": results["metadatas"][0][i]["cause"],
            "fix": results["metadatas"][0][i]["fix"],
            "distance": round(results["distances"][0][i], 4)
        })

    return similar_failures


if __name__ == "__main__":

    add_failure_examples()

    results = search_similar_failures(
        "AssertionError expected 8 but received 2"
    )

    print("\nRetrieved failures:")
    for result in results:
        print(result)
