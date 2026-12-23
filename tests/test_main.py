import pymupdf
import pytest
from unittest.mock import MagicMock
from fastapi.testclient import TestClient

import main


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    monkeypatch.setattr(main, "add_document", MagicMock())
    monkeypatch.setattr(main, "delete_document", MagicMock())

    with TestClient(main.app) as test_client:
        yield test_client


def create_test_pdf():
    pdf = pymupdf.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "This is a test PDF for DocuChat.")
    content = pdf.tobytes()
    pdf.close()
    return content


def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_upload_pdf(client):
    response = client.post(
        "/upload",
        files={
            "file": (
                "test_document.pdf",
                create_test_pdf(),
                "application/pdf"
            )
        }
    )

    assert response.status_code == 200

    result = response.json()
    document_id = result["document_id"]

    assert result["filename"] == "test_document.pdf"
    assert result["total_pages"] == 1
    assert (tmp_path_uploads() / f"{document_id}.pdf").exists()
    assert (tmp_path_uploads() / f"{document_id}.txt").exists()


def tmp_path_uploads():
    from pathlib import Path
    return Path("uploads")


def test_reject_non_pdf(client):
    response = client.post(
        "/upload",
        files={
            "file": ("test.txt", b"Not a PDF", "text/plain")
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Only PDF files are supported."


def test_reject_empty_pdf(client):
    pdf = pymupdf.open()
    pdf.new_page()
    content = pdf.tobytes()
    pdf.close()

    response = client.post(
        "/upload",
        files={
            "file": ("empty.pdf", content, "application/pdf")
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "No readable text found in this PDF."


def test_list_documents(client):
    client.post(
        "/upload",
        files={
            "file": ("garden.pdf", create_test_pdf(), "application/pdf")
        }
    )

    response = client.get("/documents")

    assert response.status_code == 200

    documents = response.json()["documents"]

    assert len(documents) == 1
    assert documents[0]["filename"] == "garden.pdf"


def test_delete_document(client):
    upload_response = client.post(
        "/upload",
        files={
            "file": ("delete_me.pdf", create_test_pdf(), "application/pdf")
        }
    )

    document_id = upload_response.json()["document_id"]

    response = client.delete(f"/documents/{document_id}")

    assert response.status_code == 200
    assert not (tmp_path_uploads() / f"{document_id}.pdf").exists()


def test_delete_missing_document(client):
    response = client.delete("/documents/nonexistent-id")

    assert response.status_code == 404


def test_ask_question(client, monkeypatch):
    monkeypatch.setattr(
        main,
        "search_document_store",
        lambda document_id, question: [
            {
                "page": 1,
                "text": "The garden is located in Toronto.",
                "score": 0.95
            }
        ]
    )

    monkeypatch.setattr(
        main,
        "get_document_filename",
        lambda document_id: "garden.pdf"
    )

    monkeypatch.setattr(
        main,
        "generate_answer",
        lambda question, context, history: "The garden is located in Toronto."
    )

    response = client.post(
        "/ask",
        json={
            "document_id": "test-id",
            "question": "Where is the garden?",
            "history": []
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["answer"] == "The garden is located in Toronto."
    assert result["sources"][0]["filename"] == "garden.pdf"


def test_ask_missing_document(client, monkeypatch):
    monkeypatch.setattr(
        main,
        "search_document_store",
        lambda document_id, question: None
    )

    response = client.post(
        "/ask",
        json={
            "document_id": "missing-id",
            "question": "What is this document about?",
            "history": []
        }
    )

    assert response.status_code == 404