from services.document_processor import (
    chunk_text,
    create_search_index,
    search_document
)


def test_document_search():
    pages = [
        {
            "page": 1,
            "text": """
            DocuChat allows users to upload PDF documents.
            Users can ask questions about their documents.
            The application extracts text from PDF files.
            Documents are divided into smaller chunks.
            FAISS searches for relevant information.
            """
        }
    ]

    chunks = chunk_text(pages, chunk_size=15, overlap=3)

    faiss_index, bm25_index = create_search_index(chunks)

    results = search_document(
        "How does DocuChat find information?",
        chunks,
        faiss_index,
        bm25_index
    )

    assert len(chunks) > 0
    assert len(results) > 0

    for result in results:
        assert "text" in result
        assert "page" in result
        assert "score" in result
        assert "hybrid_score" in result


if __name__ == "__main__":
    test_document_search()