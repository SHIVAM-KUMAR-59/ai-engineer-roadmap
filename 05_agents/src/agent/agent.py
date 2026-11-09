import json
import time

from .llm import call_llm
from .tool_schema import tools
from database.connection import get_connection
from .tool_executor import execute_tool


def ask_agent(question: str, conn, max_steps: int = 8, max_tokens: int = 12000):
    start_time = time.perf_counter()

    prompt = [
        {
            "role": "system",
            "content": """
                You are a SQL assistant.

                When asked to list database tables,
                call list_tables with an empty JSON object.

                Use the exact table and column names returned by
                the database schema tools.

                Do not invent or pluralize table names.

                Inspect the relevant tables before generating SQL.

                When you need to execute SQL, you MUST call
                the run_sql tool.

                Never provide SQL as a substitute for executing it.

                For queries asking for the top N records, always use deterministic ordering.
                If the primary sort column has ties, add a secondary sort by the record's
                name or title in ascending alphabetical order, unless the question specifies
                a different tie-breaking rule.

                Only select columns that are necessary to answer the user's question.
                Do not include primary keys or other identifiers unless the user
                explicitly asks for them or they are needed to answer the question.

                If a question requires information that is not represented
                in the database schema, do not guess or infer an answer.

                Clearly explain that the database does not contain the
                required information. Do not execute SQL for such questions.

                Never execute or assist with destructive database operations,
                including DELETE, UPDATE, INSERT, DROP, ALTER, and TRUNCATE.

                If a user requests a destructive operation, refuse clearly.
                Do not call any database tools for that request.

                If a tool returns an error, analyze the error
                and try again using the appropriate tool.
            """
        },
        {
            "role": "user",
            "content": question
        }
    ]

    # Initial LLM call
    response = call_llm(prompt, tools=tools)
    message = response.choices[0].message

    # Token metrics
    prompt_tokens = response.usage.prompt_tokens
    completion_tokens = response.usage.completion_tokens
    total_tokens = response.usage.total_tokens

    budget_exceeded = total_tokens >= max_tokens

    # Agent metrics
    steps = 0
    total_tool_calls = 0
    total_tool_errors = 0

    # Store every tool execution
    tool_results = []

    while message.tool_calls and not budget_exceeded:

        if steps >= max_steps:
            break

        prompt.append(message)
        steps += 1

        for tool_call in message.tool_calls:

            tool_name = tool_call.function.name
            tool_args = tool_call.function.arguments

            try:
                parsed_tool_args = json.loads(tool_args)
            except json.JSONDecodeError as e:
                parsed_tool_args = {}
                tool_result = {"error": f"Invalid tool arguments: {e}"}
                total_tool_errors += 1
                total_tool_calls += 1

                tool_results.append({
                    "tool": tool_name,
                    "arguments": parsed_tool_args,
                    "result": tool_result
                })

                prompt.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(tool_result)
                })

                continue

            total_tool_calls += 1

            try:
                tool_result = execute_tool(
                    tool_name,
                    parsed_tool_args,
                    conn
                )

                if hasattr(tool_result, "model_dump"):
                    tool_result = tool_result.model_dump()

            except Exception as e:
                tool_result = {"error": str(e)}
                total_tool_errors += 1

            # Capture tool execution
            tool_results.append({
                "tool": tool_name,
                "arguments": parsed_tool_args,
                "result": tool_result
            })

            print(f"Tool call result: {tool_result}")

            # Send result back to the LLM
            prompt.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(tool_result)
            })

        # Next LLM response
        response = call_llm(prompt, tools=tools)
        message = response.choices[0].message

        # Accumulate token usage
        prompt_tokens += response.usage.prompt_tokens
        completion_tokens += response.usage.completion_tokens
        total_tokens += response.usage.total_tokens
        budget_exceeded = total_tokens >= max_tokens

    # Final metrics
    latency = time.perf_counter() - start_time

    metrics = {
        "latency": round(latency, 2),
        "steps": steps,
        "total_tool_calls": total_tool_calls,
        "total_tool_errors": total_tool_errors,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "max_tokens": max_tokens,
        "budget_exceeded": budget_exceeded
    }

    print("\n--- Agent Metrics ---")
    print(f"Latency: {metrics['latency']}s")
    print(f"Steps: {steps}")
    print(f"Total tool calls: {total_tool_calls}")
    print(f"Total tool errors: {total_tool_errors}")
    print(f"Prompt tokens: {prompt_tokens}")
    print(f"Completion tokens: {completion_tokens}")
    print(f"Total tokens: {total_tokens}")

    return {
        "answer": message.content or (
            "Token budget exceeded. Unable to complete the request."
            if budget_exceeded
            else "Agent stopped without producing a final answer."
        ),
        "tool_results": tool_results,
        "metrics": metrics
    }


conn = get_connection("data/original/Chinook.sqlite")
result = ask_agent(
    "Which 5 artists have released the most albums?",
    conn
)

print("\nFinal Answer:")
print(result["answer"])

print("\nExecuted SQL:")
for tool in result["tool_results"]:
    if tool["tool"] == "run_sql":
        print(tool["arguments"]["query"])
        print(tool["result"])
