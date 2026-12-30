
import os
import sys

from langchain_nvidia_ai_endpoints import ChatNVIDIA

api_key = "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"

if not api_key:
    raise ValueError("NVIDIA_API_KEY environment variable is missing")

client = ChatNVIDIA(
    model="nvidia/nemotron-3.5-bolt-e4b",
    api_key=api_key,
    temperature=0.3,
    top_p=0.95,
    max_completion_tokens=1024,
    timeout=180,
)

lc_messages = [
    {
        "role": "user",
        "content": """
        Write a professional job application email for this opportunity.

        Job Role: Junior LLM Developer
        Company: Aster Labs
        Location: Noida (Hybrid)

        Required Skills:
        - Python
        - RAG
        - ChromaDB

        HR Email: hrtestemail123@gmail.com

        Highlight my experience in Python, RAG pipelines,
        LLMs, vector databases, and AI chatbot development.

        Generate a professional subject and email body.
        """
    }
]

print("\nCalling NVIDIA Nemotron...")
print("=" * 60)

try:
    for chunk in client.stream(lc_messages):
        reasoning = chunk.additional_kwargs.get("reasoning_content")

        if reasoning:
            print(reasoning, end="", flush=True)

        if chunk.content:
            if isinstance(chunk.content, str):
                print(chunk.content, end="", flush=True)
            else:
                print(chunk.content, end="", flush=True)

    print("\n\nGeneration completed.")

except Exception as e:
    print("\nAPI ERROR:", type(e).__name__)
    print("Details:", str(e))
    sys.exit(1)
