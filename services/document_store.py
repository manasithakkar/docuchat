from services.document_processor import (
    chunk_text,
    create_search_index,
    search_document
)

documents = {}


def add_document(document_id, filename, pages):
    chunks = chunk_text(pages)

    faiss_index, bm25_index = create_search_index(chunks)

    documents[document_id] = {
        "filename": filename,
        "chunks": chunks,
        "faiss_index": faiss_index,
        "bm25_index": bm25_index
    }


def search_document_store(document_id, question):
    if document_id not in documents:
        return None

    document = documents[document_id]

    return search_document(
        question,
        document["chunks"],
        document["faiss_index"],
        document["bm25_index"]
    )

def delete_document(document_id):
    if document_id not in documents:
        return False

    del documents[document_id]
    return True

def get_document_filename(document_id):
    document = documents.get(document_id)
    return document["filename"] if document else None