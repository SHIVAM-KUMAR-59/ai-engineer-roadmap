import groq
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("API_KEY")

if not api_key:
    raise ValueError("API_KEY not found. Please check your .env file.")

client = groq.Client(api_key=api_key)


def call_llm(
    prompt: list[dict[str, str]],
    model: str = "openai/gpt-oss-120b",
    tools: list[dict] | None = None
):
    if tools:
        chat_completion = client.chat.completions.create(
            messages=prompt,
            model=model,
            tools=tools,
            tool_choice="auto"
        )
    else:
        chat_completion = client.chat.completions.create(
            messages=prompt,
            model=model
        )

    return chat_completion