import requests


def generate_answer(question, context, history=None):
    history_text = ""

    if history:
        history_text = "\n".join(
            f"User: {item['question']}\nAssistant: {item['answer']}"
            for item in history[-5:]
        )

    prompt = f"""
You answer questions using the supplied document context.

Rules:
1. Use ONLY facts explicitly stated in the document context.
2. Use conversation history only to understand follow-up questions.
3. Never treat previous answers as independent factual evidence.
4. Answer directly and concisely.
5. Combine relevant facts from different passages when necessary.
6. Do not assume a technology was used for a task just because both appear in the same section.
7. When listing experience with a specific technology, include only tasks where the document explicitly connects that technology to the task.
8. Clearly distinguish explicit experience from related or indirect experience.
9. Never invent responsibilities, technologies, or achievements.
10. If information is unavailable, say:
"I could not find this information in the document."
11. Never use phrases such as "likely", "probably", or "presumably" to guess missing details.
12. If a technology is not explicitly connected to a task, do not attribute that task to the technology.

Conversation History:
{history_text}

Document Context:
{context}

Current Question:
{question}

Answer:
"""

    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "llama3.2:3b",
            "prompt": prompt,
            "stream": False
        }
    )

    response.raise_for_status()

    return response.json()["response"]