import groq
import os
import json
from dotenv import load_dotenv
from tools import tools

load_dotenv()

api_key = os.getenv("API_KEY")

if not api_key:
    raise ValueError("API_KEY not found. Please check your .env file.")

client = groq.Client(api_key=api_key)


def call_llm(prompt: list[dict[str, str]], model: str = "openai/gpt-oss-20b") -> str | None:
    chat_completion = client.chat.completions.create(
        messages=prompt,
        model=model,
        tools=tools,
        tool_choice="auto"
    )

    print("Content:", chat_completion.choices[0].message.content)
    print("Tool calls:", chat_completion.choices[0].message.tool_calls)

    tool_calls = chat_completion.choices[0].message.tool_calls
    for tool_call in tool_calls:
        print(f"Tool call ID: {tool_call.id}")
        print(f"Tool call function name: {tool_call.function.name}")
        print(f"Arguments: {json.loads(tool_call.function.arguments)}")

    return chat_completion.choices[0].message.content


if __name__ == "__main__":
    response = call_llm([
       {"role": "user", "content": "Describe the Invoice table and show its columns."}
    ])
    print(response)