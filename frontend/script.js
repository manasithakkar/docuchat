
const API_URL = "http://127.0.0.1:8000";

const uploadButton = document.getElementById("uploadButton");
const fileInput = document.getElementById("fileInput");
const documentList = document.getElementById("documentList");
const messages = document.getElementById("messages");
const questionInput = document.getElementById("questionInput");
const sendButton = document.getElementById("sendButton");
const chatForm = document.getElementById("chatForm");

let currentDocumentId = null;
let conversationHistory = [];
let documentLoadRequest = 0;

function showWelcome(title, description) {
    messages.innerHTML = `
        <div class="welcome">
            <h1>${title}</h1>
            <p>${description}</p>
        </div>
    `;
}

function selectDocument(documentId) {
    const buttons = documentList.querySelectorAll(".document-button");

    const selectedButton = Array.from(buttons).find(
        button => button.dataset.documentId === documentId
    );

    if (!selectedButton) {
        throw new Error(`Document button not found for ID: ${documentId}`);
    }

    currentDocumentId = documentId;
    conversationHistory = [];

    buttons.forEach(button => {
        button.classList.toggle(
            "selected",
            button.dataset.documentId === documentId
        );
    });

    questionInput.disabled = false;
    sendButton.disabled = false;

    showWelcome(
        "What would you like to know?",
        "Ask questions about your selected document."
    );
}

// Upload document
uploadButton.addEventListener("click", () => {
    fileInput.click();
});

fileInput.addEventListener("change", async () => {
    const file = fileInput.files[0];

    if (!file) return;

    if (!file.name.toLowerCase().endsWith(".pdf")) {
        alert("Please select a PDF file.");
        fileInput.value = "";
        return;
    }

    const formData = new FormData();
    formData.append("file", file);

    uploadButton.disabled = true;
    uploadButton.textContent = "Uploading...";

    try {
        const response = await fetch(`${API_URL}/upload`, {
            method: "POST",
            body: formData
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Upload failed.");
        }

        await loadSavedDocuments(result.document_id);

        if (currentDocumentId !== result.document_id) {
            throw new Error("The uploaded PDF could not be selected.");
        }

        showWelcome(
            "Document uploaded!",
            `${result.filename} is ready. Ask a question!`
        );

    } catch (error) {
        console.error("Upload error:", error);
        alert(error.message);
    } finally {
        uploadButton.disabled = false;
        uploadButton.textContent = "+ Upload document";
        fileInput.value = "";
    }
});

// Submit chat question
chatForm.addEventListener("submit", event => {
    event.preventDefault();
    sendQuestion();
});

// Send question
async function sendQuestion() {
    const question = questionInput.value.trim();

    if (!question || !currentDocumentId) return;

    const selectedDocumentId = currentDocumentId;

    addMessage(question, "user");

    questionInput.value = "";
    questionInput.disabled = true;
    sendButton.disabled = true;

    const loadingMessage = addMessage("Thinking...", "assistant");

    try {
        const response = await fetch(`${API_URL}/ask`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                document_id: selectedDocumentId,
                question: question,
                history: conversationHistory
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Something went wrong.");
        }

        if (currentDocumentId !== selectedDocumentId) return;

        const answer = result.answer || result.message;

        loadingMessage.textContent = answer;

        conversationHistory.push({
            question: question,
            answer: answer
        });

        if (result.sources && result.sources.length > 0) {
            const sourcesContainer = document.createElement("details");
            sourcesContainer.className = "sources";

            const summary = document.createElement("summary");
            summary.textContent = `Sources (${result.sources.length})`;

            sourcesContainer.appendChild(summary);

            result.sources.forEach(source => {
                const sourceItem = document.createElement("div");
                sourceItem.className = "source-item";

                const heading = document.createElement("strong");
                heading.textContent =
                    `${source.filename} · Page ${source.page} · Similarity: ${source.score.toFixed(3)}`;

                const content = document.createElement("p");
                content.textContent = source.text;

                sourceItem.appendChild(heading);
                sourceItem.appendChild(content);
                sourcesContainer.appendChild(sourceItem);
            });

            loadingMessage.appendChild(sourcesContainer);
        }

    } catch (error) {
        if (currentDocumentId === selectedDocumentId) {
            loadingMessage.textContent = `Error: ${error.message}`;
        }
    } finally {
        if (currentDocumentId === selectedDocumentId) {
            questionInput.disabled = false;
            sendButton.disabled = false;
            questionInput.focus();
        }
    }
}

// Display chat messages
function addMessage(text, sender) {
    const message = document.createElement("div");

    message.className = `message ${sender}`;
    message.textContent = text;

    messages.appendChild(message);
    messages.scrollTop = messages.scrollHeight;

    return message;
}

// Display document list
function displayDocuments(documents, selectedDocumentId = null) {
    documentList.innerHTML = "";

    documents.forEach(doc => {
        const documentItem = document.createElement("div");
        documentItem.className = "document-item";

        const button = document.createElement("button");
        button.textContent = doc.filename;
        button.className = "document-button";
        button.dataset.documentId = doc.document_id;

        button.addEventListener("click", () => {
            selectDocument(doc.document_id);
        });

        const deleteButton = document.createElement("button");
        deleteButton.textContent = "×";
        deleteButton.className = "delete-button";
        deleteButton.title = "Delete document";

        deleteButton.addEventListener("click", () => {
            deleteDocument(doc.document_id, doc.filename);
        });

        documentItem.appendChild(button);
        documentItem.appendChild(deleteButton);
        documentList.appendChild(documentItem);
    });

    let documentToSelect;

    if (selectedDocumentId) {
        documentToSelect = documents.find(
            doc => doc.document_id === selectedDocumentId
        );

        if (!documentToSelect) {
            throw new Error(
                `Uploaded document not found in list: ${selectedDocumentId}`
            );
        }
    } else {
        documentToSelect = documents.find(
            doc => doc.document_id === currentDocumentId
        ) || documents[0];
    }

    if (documentToSelect) {
        selectDocument(documentToSelect.document_id);
    } else {
        currentDocumentId = null;
        conversationHistory = [];

        questionInput.disabled = true;
        sendButton.disabled = true;

        documentList.innerHTML =
            '<p class="empty">No documents uploaded yet.</p>';

        showWelcome(
            "What would you like to know?",
            "Upload a document and ask questions about it."
        );
    }
}

// Load saved documents
async function loadSavedDocuments(selectedDocumentId = null) {
    const requestId = ++documentLoadRequest;

    const response = await fetch(`${API_URL}/documents`);
    const result = await response.json();

    if (!response.ok) {
        throw new Error("Could not load saved documents.");
    }

    // Ignore older requests that finish after newer ones.
    if (requestId !== documentLoadRequest) return;

    displayDocuments(result.documents, selectedDocumentId);
}

// Delete document
async function deleteDocument(documentId, filename) {
    const confirmed = confirm(
        `Are you sure you want to delete "${filename}"?`
    );

    if (!confirmed) return;

    try {
        const response = await fetch(
            `${API_URL}/documents/${documentId}`,
            { method: "DELETE" }
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Could not delete document.");
        }

        if (currentDocumentId === documentId) {
            currentDocumentId = null;
        }

        await loadSavedDocuments();

    } catch (error) {
        alert(error.message);
    }
}

// Load documents on startup
loadSavedDocuments().catch(error => {
    console.error("Document loading failed:", error);
});
