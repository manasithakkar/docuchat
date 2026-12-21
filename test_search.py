from services.document_processor import (
    chunk_text,
    create_search_index,
    search_document
)

text = """
DocuChat allows users to upload PDF documents.
Users can ask questions about their documents.
The application extracts text from PDF files.
Documents are divided into smaller chunks.
FAISS searches for relevant information.
"""

chunks = chunk_text(text, chunk_size=15, overlap=3)

index = create_search_index(chunks)

results = search_document(
    "How does DocuChat find information?",
    chunks,
    index
)

for result in results:
    print(result)