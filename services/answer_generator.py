import requests


def generate_answer(question, context):
    prompt = f"""
    You answer questions using the supplied document context.

    Rules:
    1. Use ONLY facts explicitly stated in the context.
    2. Answer the question directly and concisely.
    3. Include relevant names, numbers, technologies, and examples.
    4. Combine relevant facts from different passages.
    5. Never invent, assume, or reinterpret information.
    6. Do not add disclaimers or commentary.
    7. If the information is unavailable, say:
    "I could not find this information in the document."

    Context:
    {context}

    Question:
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