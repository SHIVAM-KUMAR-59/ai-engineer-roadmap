import argparse
import json
from pathlib import Path
from enum import Enum
from pydantic import BaseModel, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict
from groq import Groq


class Settings(BaseSettings):
    api_key: str
    debug_mode: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
client = Groq(api_key=settings.api_key)


class RemotePolicyEnum(str, Enum):
    remote = "remote"
    hybrid = "hybrid"
    onsite = "onsite"
    unspecified = "unspecified"


class EmploymentTypeEnum(str, Enum):
    full_time = "full_time"
    internship = "internship" 
    contract = "contract"
    unspecified = "unspecified"


class SeniorityEnum(str, Enum):
    intern = "intern"
    junior = "junior"
    mid = "mid"
    senior = "senior"
    unspecified = "unspecified"


class SalaryObject(BaseModel):
    min: int | None
    max: int | None
    currency: str | None
    period: str | None


class Job(BaseModel):
    title: str | None
    company: str | None
    location: str | None
    remote_policy: RemotePolicyEnum
    employment_type: EmploymentTypeEnum
    seniority: SeniorityEnum
    min_years_experience: int | None
    required_skills: list[str]
    nice_to_have_skills: list[str]
    salary: SalaryObject | None
    responsibilities: list[str]
    # test_field: int


SYSTEM_PROMPT = """
You are a job-description extraction assistant.

Extract information only when supported by the input.
Never invent or guess missing information.

Return a JSON object containing:
- title: string or null
- company: string or null
- location: string or null
- remote_policy: "remote", "hybrid", "onsite", or "unspecified"
- employment_type: "full_time", "internship", "contract", or "unspecified"
- seniority: "intern", "junior", "mid", "senior", or "unspecified"
- min_years_experience: integer or null
- required_skills: array of strings
- nice_to_have_skills: array of strings
- salary: object or null
- responsibilities: array of up to 5 short strings

Normalize the salary object and the salary object must contain:
- min: number or null
- max: number or null
- currency: string or null
- period: string or null

Salary normalization rules:
- LPA: Convert lakhs per annum to annual INR amounts. For example, ₹30–45 LPA → min: 3000000, max: 4500000, currency: "INR", period: "annual".
- Monthly salary: Preserve the actual monthly amounts. For example, ₹25,000/month → min: 25000, max: 25000, currency: "INR", period: "monthly".
- Annual salary: Preserve the annual amounts without multiplying them again. For example, $100,000–$120,000/year → min: 100000, max: 120000, currency: "USD", period: "annual".
- Unknown salary: If the description says "Competitive" without specifying an amount, don't invent numbers. Use null for unknown amounts.
- Missing salary: Use salary: null if no salary information is provided.
- Also standardize currency to ISO codes such as INR and USD, rather than symbols such as ₹ or $.
- period must be "hourly", "monthly", or "annual", or null if unknown.
- If only a minimum salary is stated, populate min and set max to null.
- If only a maximum salary is stated, populate max and set min to null.
- If the salary is stated as a single exact amount, set min and max to that amount.
- If salary information is absent, return salary: null.
- If compensation is mentioned but the amount is unknown, return a salary object with unknown numeric values set to null.

For missing information, use null for nullable fields,
"unspecified" for enum fields, and empty arrays for missing lists.

If the input is clearly not a job description, return:
{"error": "Provided input is not a valid job description."}

Return only valid JSON. Do not include Markdown fences.
"""


EXCHANGE_RATES_TO_INR = {
    "INR": 1.0,
    "USD": 85.0,
    "EUR": 92.0,
}

PERIODS_PER_YEAR = {
    "LPA": 1,
    "monthly": 12,
    "annual": 1,
}


def normalize_salary(
    minimum: float | None,
    maximum: float | None,
    currency: str,
    period: str,
    target_currency: str = "INR",
) -> dict:
    currency = currency.upper()
    target_currency = target_currency.upper()

    if currency not in EXCHANGE_RATES_TO_INR:
        raise ValueError(f"Unsupported currency: {currency}")

    if target_currency not in EXCHANGE_RATES_TO_INR:
        raise ValueError(f"Unsupported target currency: {target_currency}")

    if period not in PERIODS_PER_YEAR:
        raise ValueError(f"Unsupported salary period: {period}")

    def convert(amount: float | None) -> float | None:
        if amount is None:
            return None

        annual_amount = amount * PERIODS_PER_YEAR[period]

        # LPA means the amount is expressed in lakhs per annum.
        if period == "LPA":
            annual_amount *= 100_000

        amount_in_inr = annual_amount * EXCHANGE_RATES_TO_INR[currency]
        return amount_in_inr / EXCHANGE_RATES_TO_INR[target_currency]

    normalized_minimum = convert(minimum)
    normalized_maximum = convert(maximum)

    if (
        normalized_minimum is not None
        and normalized_maximum is not None
        and normalized_minimum > normalized_maximum
    ):
        raise ValueError("Minimum salary cannot exceed maximum salary.")

    return {
        "minimum_annual": normalized_minimum,
        "maximum_annual": normalized_maximum,
        "currency": target_currency,
        "period": "annual",
    }


def execute_tool(tool_call) -> str:
    """Execute a tool requested by the model and return its result."""
    function_name = tool_call.function.name
    arguments = json.loads(tool_call.function.arguments)

    if function_name == "normalize_salary":
        result = normalize_salary(**arguments)
        return json.dumps(result)

    raise ValueError(f"Unknown tool: {function_name}")


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "normalize_salary",
            "description": (
                "Convert a salary range into annual amounts in the target currency. "
                "Use this when the job description provides a salary amount. "
                "For LPA, provide the amount in lakhs, such as 30 for 30 LPA. "
                "For monthly salaries, provide the monthly amount."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "minimum": {
                        "type": ["number", "null"],
                        "description": "Minimum salary in the original unit."
                    },
                    "maximum": {
                        "type": ["number", "null"],
                        "description": "Maximum salary in the original unit."
                    },
                    "currency": {
                        "type": "string",
                        "enum": ["INR", "USD", "EUR"]
                    },
                    "period": {
                        "type": "string",
                        "enum": ["LPA", "monthly", "annual"]
                    },
                    "target_currency": {
                        "type": "string",
                        "enum": ["INR", "USD", "EUR"]
                    }
                },
                "required": [
                    "minimum",
                    "maximum",
                    "currency",
                    "period",
                    "target_currency"
                ],
                "additionalProperties": False
            }
        }
    }
]


MAX_ATTEMPTS = 3
MAX_TOOL_ROUNDS = 5


def llm_call(job_description: str) -> None:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": job_description},
    ]

    for attempt in range(1, MAX_ATTEMPTS + 1):
        print(f"\n ============ ATTEMPT {attempt} / {MAX_ATTEMPTS} ============")

        try:
            for _ in range(MAX_TOOL_ROUNDS):
                chat_completion = client.chat.completions.create(
                    model="openai/gpt-oss-20b",
                    messages=messages,
                    tools=TOOLS,
                    tool_choice="auto",
                )

                message = chat_completion.choices[0].message

                # If the model requests a tool, execute it.
                if message.tool_calls:
                    messages.append(
                        {
                            "role": "assistant",
                            "content": message.content,
                            "tool_calls": [
                                {
                                    "id": call.id,
                                    "type": "function",
                                    "function": {
                                        "name": call.function.name,
                                        "arguments": call.function.arguments,
                                    },
                                }
                                for call in message.tool_calls
                            ],
                        }
                    )

                    for tool_call in message.tool_calls:
                        tool_result = execute_tool(tool_call)

                        print(f"Executed tool: {tool_call.function.name}")
                        print(f"Tool result: {tool_result}")

                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": tool_call.id,
                                "content": tool_result,
                            }
                        )

                    # Send the tool result back to the model.
                    continue

                # The model has returned its final answer.
                result = message.content

                if not result:
                    raise ValueError("Model returned an empty response.")

                parsed_result = json.loads(result)

                if "error" in parsed_result:
                    print(json.dumps(parsed_result))
                    return

                job = Job.model_validate(parsed_result)
                print(job.model_dump_json(indent=2))
                return

            raise RuntimeError("Maximum tool-call rounds reached.")

        except (json.JSONDecodeError, ValidationError, ValueError, RuntimeError) as exc:
            print(f"Attempt {attempt} failed: {exc}")

    print("\n ============ TASK FAILED: MAX RETRY ATTEMPTS REACHED ============")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract structured data from a job description."
    )
    parser.add_argument(
        "file",
        type=Path,
        help="Path to a text file containing the job description.",
    )
    args = parser.parse_args()

    try:
        job_description = args.file.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        parser.error(f"File not found: {args.file}")
    except OSError as exc:
        parser.error(f"Could not read file: {exc}")

    if not job_description:
        parser.error("The job description file is empty.")

    llm_call(job_description)


if __name__ == "__main__":
    main()
