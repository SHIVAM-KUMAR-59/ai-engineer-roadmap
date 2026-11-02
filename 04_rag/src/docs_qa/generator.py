import os

from groq import Groq
from dotenv import load_dotenv

from .chunker import Chunk

load_dotenv()


class Generator:
    def __init__(self):
        api_key = os.getenv("API_KEY")
        if not api_key:
            raise ValueError("API_KEY is missing. Add it to your .env file.")

        self.client = Groq(api_key=api_key)
        self.model = "openai/gpt-oss-20b"

    def generate(self, query: str, chunks: list[Chunk]) -> str:
        context_parts = []

        for chunk in chunks:
            context_parts.append(
                f"[Source: {chunk.source} | Chunk: {chunk.chunk_id}]\n{chunk.text}"
            )

        context = "\n\n---\n\n".join(context_parts)

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a PostgreSQL documentation assistant. "
                        "Answer the user's question using only the provided context. "
                        "If the context does not contain enough information, say so. "
                        "Cite sources using the Markdown filename, for example "
                        "[index-types.md]. Do not invent citations or facts."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Context:\n{context}\n\nQuestion:\n{query}",
                },
            ],
            temperature=0.2,
        )

        answer = response.choices[0].message.content
        return answer or "No answer was generated."