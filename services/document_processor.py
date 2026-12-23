import re

from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi
import faiss
import numpy as np


model = SentenceTransformer("all-MiniLM-L6-v2")


def chunk_text(pages, chunk_size=250, overlap=40):
    section_headers = [
        "PROFILE",
        "TECHNICAL SKILLS",
        "EMPLOYMENT HISTORY",
        "RESEARCH & TEACHING EXPERIENCE",
        "MACHINE LEARNING & AI PROJECTS",
        "EDUCATION"
    ]

    pattern = r"(?im)^\s*(" + "|".join(
        re.escape(header) for header in section_headers
    ) + r")\s*$"

    chunks = []

    for page_data in pages:
        page_number = page_data["page"]
        text = page_data["text"]

        matches = list(re.finditer(pattern, text))
        sections = []

        if not matches:
            sections = [text]
        else:
            if matches[0].start() > 0:
                sections.append(text[:matches[0].start()])

            for i, match in enumerate(matches):
                start = match.start()
                end = (
                    matches[i + 1].start()
                    if i + 1 < len(matches)
                    else len(text)
                )
                sections.append(text[start:end])

        for section in sections:
            words = section.split()

            if not words:
                continue

            start = 0

            while start < len(words):
                end = start + chunk_size
                chunk = " ".join(words[start:end])

                chunks.append({
                    "text": chunk,
                    "page": page_number
                })

                if end >= len(words):
                    break

                start = end - overlap

    return chunks


def tokenize(text):
    return re.findall(r"\b\w+\b", text.lower())


def create_search_index(chunks):
    chunk_texts = [chunk["text"] for chunk in chunks]

    embeddings = model.encode(chunk_texts)
    embeddings = np.array(embeddings).astype("float32")

    faiss.normalize_L2(embeddings)

    faiss_index = faiss.IndexFlatIP(embeddings.shape[1])
    faiss_index.add(embeddings)

    tokenized_chunks = [
        tokenize(text) for text in chunk_texts
    ]

    bm25_index = BM25Okapi(tokenized_chunks)

    return faiss_index, bm25_index


def search_document(
    question,
    chunks,
    faiss_index,
    bm25_index,
    top_k=5
):
    question_embedding = model.encode([question])
    question_embedding = np.array(
        question_embedding
    ).astype("float32")

    faiss.normalize_L2(question_embedding)

    semantic_k = min(8, len(chunks))

    scores, indices = faiss_index.search(
        question_embedding,
        semantic_k
    )

    semantic_ranks = {
        int(idx): rank
        for rank, idx in enumerate(indices[0], start=1)
        if idx >= 0
    }

    keyword_scores = bm25_index.get_scores(
        tokenize(question)
    )

    keyword_indices = np.argsort(keyword_scores)[::-1][:semantic_k]

    keyword_ranks = {
        int(idx): rank
        for rank, idx in enumerate(keyword_indices, start=1)
        if keyword_scores[idx] > 0
    }

    # Combine rankings using Reciprocal Rank Fusion.
    combined_indices = set(semantic_ranks) | set(keyword_ranks)

    results = []

    for idx in combined_indices:
        semantic_rank = semantic_ranks.get(idx)
        keyword_rank = keyword_ranks.get(idx)

        hybrid_score = 0

        if semantic_rank:
            hybrid_score += 1 / (60 + semantic_rank)

        if keyword_rank:
            hybrid_score += 1 / (60 + keyword_rank)

        semantic_score = 0.0

        for score, result_idx in zip(scores[0], indices[0]):
            if int(result_idx) == idx:
                semantic_score = float(score)
                break

        results.append({
            "text": chunks[idx]["text"],
            "page": chunks[idx]["page"],
            "score": semantic_score,
            "hybrid_score": hybrid_score
        })

    results.sort(
        key=lambda item: item["hybrid_score"],
        reverse=True
    )

    return results[:top_k]