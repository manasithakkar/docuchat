const API_URL = "http://127.0.0.1:8000";

const uploadButton = document.getElementById("uploadButton");
const fileInput = document.getElementById("fileInput");
const documentList = document.getElementById("documentList");
const messages = document.getElementById("messages");

const questionInput = document.getElementById("questionInput");
const sendButton = document.getElementById("sendButton");

let currentDocumentId = null;
let conversationHistory = [];

// Upload document
uploadButton.addEventListener("click", () => {
    fileInput.click();
});

fileInput.addEventListener("change", async () => {
    const file = fileInput.files[0];

    if (!file) return;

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
            throw new Error(result.detail || "Upload failed");
        }

        await loadSavedDocuments(result.document_id);

        messages.innerHTML = `
            <div class="welcome">
                <h1>Document uploaded!</h1>
                <p>${result.filename} is ready. Ask a question!</p>
            </div>
        `;

        questionInput.disabled = false;
        sendButton.disabled = false;

    } catch (error) {
        alert(error.message);
    } finally {
        uploadButton.disabled = false;
        uploadButton.textContent = "+ Upload document";
        fileInput.value = "";
    }
});

// Handle chat form submission
const chatForm = document.getElementById("chatForm");

chatForm.addEventListener("submit", (event) => {
    event.preventDefault();
    sendQuestion();
});

async function sendQuestion() {
    const question = questionInput.value.trim();

    if (!question || !currentDocumentId) return;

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
                document_id: currentDocumentId,
                question: question,
                history: conversationHistory
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Something went wrong");
        }

        // Display the generated answer
        loadingMessage.textContent = result.answer || result.message;

        conversationHistory.push({
            question: question,
            answer: result.answer || result.message
        });

        // Display retrieved document sources
        if (result.sources && result.sources.length > 0) {
            const sourcesContainer = document.createElement("details");
            sourcesContainer.className = "sources";

            const summary = document.createElement("summary");
            summary.textContent = `Sources (${result.sources.length})`;

            sourcesContainer.appendChild(summary);

            result.sources.forEach((source, index) => {
                const sourceItem = document.createElement("div");
                sourceItem.className = "source-item";

                const heading = document.createElement("strong");
                heading.textContent = `${source.filename} · Page ${source.page} · Similarity: ${source.score.toFixed(3)}`;

                const content = document.createElement("p");
                content.textContent = source.text;

                sourceItem.appendChild(heading);
                sourceItem.appendChild(content);
                sourcesContainer.appendChild(sourceItem);
            });

            loadingMessage.appendChild(sourcesContainer);
        }

    } catch (error) {
        loadingMessage.textContent = `Error: ${error.message}`;
    } finally {
        questionInput.disabled = false;
        sendButton.disabled = false;
        questionInput.focus();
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

// Display documents in the sidebar
function displayDocuments(documents, selectedDocumentId = null) {
    documentList.innerHTML = "";

    documents.forEach((doc, index) => {
        const documentItem = document.createElement("div");
        documentItem.className = "document-item";

        const button = document.createElement("button");
        button.textContent = doc.filename;
        button.className = "document-button";

        button.addEventListener("click", () => {
            currentDocumentId = doc.document_id;
            conversationHistory = [];
            
            document.querySelectorAll(".document-button")
                .forEach(btn => btn.classList.remove("selected"));

            button.classList.add("selected");

            questionInput.disabled = false;
            sendButton.disabled = false;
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

        if (
            doc.document_id === selectedDocumentId ||
            (!selectedDocumentId && index === 0)
        ) {
            button.click();
        }
    });
}

// Delete a document
async function deleteDocument(documentId, filename) {
    const confirmed = confirm(`Are you sure you want to delete "${filename}"?`);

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
            questionInput.disabled = true;
            sendButton.disabled = true;
            messages.innerHTML = `
                <div class="welcome">
                    <h1>Document deleted</h1>
                    <p>Select another document or upload a new one.</p>
                </div>
            `;
        }

        await loadSavedDocuments();

    } catch (error) {
        alert(error.message);
    }
}

// Load previously uploaded documents
async function loadSavedDocuments(selectedDocumentId = null) {
    try {
        const response = await fetch(`${API_URL}/documents`);
        const result = await response.json();

        if (!response.ok) {
            throw new Error("Could not load saved documents.");
        }

        displayDocuments(result.documents, selectedDocumentId);

    } catch (error) {
        console.error(error);
    }
}

loadSavedDocuments();