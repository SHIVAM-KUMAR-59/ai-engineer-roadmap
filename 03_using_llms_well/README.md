# Using LLMs Well

A Python project exploring reliable LLM usage through structured outputs, Pydantic validation, retries, and tool calling using the Groq API.

The project extracts structured information from job descriptions and validates the results against a defined schema.

## Features

- Extract job details into structured JSON.
- Validate model responses using Pydantic.
- Retry when the model returns invalid JSON or fails schema validation.
- Reject inputs that aren't job descriptions.
- Normalize salary ranges using a custom tool.
- Convert salary figures to annual amounts in a target currency.
- Run automated tests against sample job descriptions.

## Tech Stack

- Python 3.13+
- [Groq API](https://console.groq.com/)
- [Groq Python SDK](https://github.com/groq/groq-python)
- [Pydantic](https://docs.pydantic.dev/)
- `python-dotenv` / Pydantic Settings

## Project Structure

```text
03_using_llms_well/
├── main.py                 # LLM calls, schemas, validation, and tool execution
├── test_all.py             # Runs the test suite
├── test-jds/               # Sample job descriptions
│   ├── 01-backend-intern.txt
│   ├── 02-messy-linkedin.txt
│   ├── 03-incomplete-description.txt
│   ├── 04-senior-role-with-salary.txt
│   └── 05-not-a-job-description.txt
├── .env                    # API credentials (not committed)
├── .gitignore
└── README.md
```

## Setup

### 1. Clone the repository

```bash
git clone <repository-url>
cd <repository-directory>/03_using_llms_well
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv .venv # for macOS/linux
python -m venv .venv # for windows
source .venv/bin/activate
```

### 3. Install dependencies

Install the packages used by the project:

```bash
pip install groq pydantic pydantic-settings python-dotenv
```

### 4. Configure the API key

Create a `.env` file in the project directory:

```env
API_KEY=your_groq_api_key
```

Use the environment variable name expected by your `Settings` class. Never commit `.env` or expose your API key.

### 5. Run the extractor

Pass a job description file to `main.py`:

```bash
python main.py test-jds/04-senior-role-with-salary.txt
```

The program extracts the job details and prints the structured JSON response.

### 6. Run the tests

```bash
python test_all.py
```

The test runner executes the sample inputs and checks the returned JSON structure, required fields, and invalid-input handling.

**Note:** These tests make real API calls, so they require a valid API key and may consume API quota.

## Project Evolution

### V1 - Basic Extraction
Used an LLM to extract job details from raw job descriptions.

### V2 - Structured Outputs
Introduced Pydantic models and JSON output to define and validate the expected schema.

### V3 - Reliability and Validation
Added retries for malformed JSON and schema validation failures, along with sample job descriptions and automated tests. Added handling for inputs that aren't valid job descriptions.

### V4 - Tool Calling
Added a custom `normalize_salary` function as an LLM tool. The model requests the tool when salary normalization is needed, Python executes it, and the result is sent back to the model to produce the final structured response.

The salary tool converts supported salary ranges into annual amounts in a target currency using a small hardcoded exchange-rate table.

## Example Output

For a job offering ₹30–45 LPA, the normalized salary is:

```json
{
  "salary": {
    "min": 3000000,
    "max": 4500000,
    "currency": "INR",
    "period": "annual"
  }
}
```

Exchange rates are illustrative and hardcoded, so they should not be used for financial decisions.

## Learning Goals

This project demonstrates how to build more reliable LLM applications by combining prompting, structured data, validation, retries, automated testing, and tool calling.