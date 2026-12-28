"""Talk to the language model that runs on this computer with Ollama."""

import json

from ollama import chat

MODEL = "qwen3.5:4b"


def ask_model(rules, text, properties):
    """Ask the model. It must answer with exactly these fields."""
    answer = chat(
        model=MODEL,
        messages=[{"role": "system", "content": rules}, {"role": "user", "content": text}],
        format={"type": "object", "properties": properties, "required": list(properties)},
        think=False,
        options={"temperature": 0, "num_ctx": 4096, "num_predict": 400},
    )
    return json.loads(answer.message.content)
