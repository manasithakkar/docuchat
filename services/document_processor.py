from sentence_transformers import SentenceTransformer
import faiss
import numpy as np


# Load the embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")


def chunk_text(text, chunk_size=500, overlap=50):
    """
    Divide document text into smaller overlapping chunks.
    """

    words = text.split()
    chunks = []

    start = 0

    while start < len(words):
        end = start + chunk_size

        chunk = " ".join(words[start:end])
        chunks.append(chunk)

        start += chunk_size - overlap

    return chunks


def create_search_index(chunks):
    """
    Convert chunks into embeddings and store them in FAISS.
    """

    embeddings = model.encode(chunks)

    embeddings = np.array(embeddings).astype("float32")

    faiss.normalize_L2(embeddings)

    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)

    return index


def search_document(question, chunks, index, top_k=3):
    """
    Find the most relevant document chunks for a question.
    """

    question_embedding = model.encode([question])

    question_embedding = np.array(
        question_embedding
    ).astype("float32")

    faiss.normalize_L2(question_embedding)

    scores, indices = index.search(question_embedding, top_k)

    results = []

    for score, idx in zip(scores[0], indices[0]):
        if idx < len(chunks):
            results.append({
                "text": chunks[idx],
                "score": float(score)
            })

    return results