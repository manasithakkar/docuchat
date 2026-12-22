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
    2. Use conversation history to understand follow-up questions.
    3. Never treat previous answers as independent factual evidence.
    4. Answer directly and concisely.
    5. Include relevant names, numbers, technologies, and examples.
    6. Combine relevant facts from different passages.
    7. Never invent or assume information.
    8. If information is unavailable, say:
    "I could not find this information in the document."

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