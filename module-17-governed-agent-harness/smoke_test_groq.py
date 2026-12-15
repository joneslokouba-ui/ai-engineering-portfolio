"""One-off live check that the Groq adapter works. Run from the module root:

    python smoke_test_groq.py

Needs GROQ_API_KEY (and optionally GROQ_MODEL) in .env or the environment.
"""
from src.harness.llm import GroqClient

client = GroqClient()
response = client.chat([{"role": "user", "content": "Reply with the single word: ready"}], [])
print("model:", client.model)
print("reply:", response.content)
print("tokens:", response.prompt_tokens, "in /", response.completion_tokens, "out")