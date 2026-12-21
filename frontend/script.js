
const uploadButton = document.getElementById("uploadButton");
const fileInput = document.getElementById("fileInput");
const documentList = document.getElementById("documentList");
const messages = document.getElementById("messages");

const questionInput = document.getElementById("questionInput");
const sendButton = document.getElementById("sendButton");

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
        const response = await fetch("http://127.0.0.1:8000/upload", {
            method: "POST",
            body: formData
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Upload failed");
        }

        documentList.innerHTML = `
            <p>📄 ${result.filename}</p>
            <small>${result.total_pages} pages</small>
        `;

        messages.innerHTML = `
            <div class="welcome">
                <h1>Document uploaded!</h1>
                <p>${result.filename} is ready for the next step.</p>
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
