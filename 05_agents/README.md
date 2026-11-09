# SQL Agent

A tool-using SQL agent built with Python, Groq, and SQLite. The project
explores how to build a reliable database question-answering system
using LLMs, structured tool calling, SQL validation, execution
safeguards, and evaluation-driven improvements.

The agent accepts natural-language questions, inspects the database
schema, generates SQL, executes queries through database tools, and
summarizes the results.

## Contents

-   [Project Objective](#project-objective)
-   [Features](#features)
-   [Tech Stack](#tech-stack)
-   [Architecture](#architecture)
-   [Project Structure](#project-structure)
-   [Getting Started](#getting-started)
    -   [1. Clone the repository](#1-clone-the-repository)
    -   [2. Create a virtual
        environment](#2-create-a-virtual-environment)
    -   [3. Install dependencies](#3-install-dependencies)
    -   [4. Configure environment
        variables](#4-configure-environment-variables)
    -   [5. Prepare the database](#5-prepare-the-database)
    -   [6. Run the agent](#6-run-the-agent)
-   [Available Database Tools](#available-database-tools)
    -   [1. `list_tables`](#1-list_tables)
    -   [2. `describe_table`](#2-describe_table)
    -   [3. `run_sql`](#3-run_sql)
-   [Agent Execution](#agent-execution)
-   [SQL Safety and Guardrails](#sql-safety-and-guardrails)
-   [Evaluation Framework](#evaluation-framework)
    -   [Evaluation Dataset](#evaluation-dataset)
    -   [Gold Results](#gold-results)
    -   [Evaluation Script](#evaluation-script)
    -   [Run a Single Evaluation](#run-a-single-evaluation)
    -   [Run the Full Evaluation](#run-the-full-evaluation)
-   [Testing](#testing)
-   [Development and Improvement
    Process](#development-and-improvement-process)
    -   [V1 - Baseline](#v1---baseline)
    -   [V2 - Agent Loop](#v2---agent-loop)
    -   [V3 - Safety and Guardrails](#v3---safety-and-guardrails)
    -   [V4 - Logging and Replay](#v4---logging-and-replay)
    -   [V5 - Failure Analysis and Improvement](#v5---failure-analysis-and-improvement)
-   [Evaluation Improvements](#evaluation-improvements)
-   [Key Design Decisions](#key-design-decisions)

---

## Project Objective

The objective of this project is to understand and implement a reliable
LLM-powered SQL agent, moving beyond basic text-to-SQL generation.

It demonstrates practical experience with:

-   LLM tool calling.
-   Agent orchestration.
-   Structured database inspection.
-   Natural-language to SQL generation.
-   SQL parsing and validation.
-   Database security.
-   Error handling.
-   Evaluation-driven development.
-   Automated testing.
-   Token and execution management.

The focus is not simply generating SQL, but building a system that can
inspect, reason, execute, validate, and respond safely.


## Features

-   Natural-language to SQL generation.
-   Tool-based database interaction.
-   Automatic schema discovery.
-   Multi-step agent execution loop.
-   SQL validation using SQLGlot.
-   Read-only SQLite database access.
-   SELECT-only query enforcement.
-   Query execution timeout.
-   Maximum result-row limit.
-   Token budget and maximum agent steps.
-   Error handling and SQL correction attempts.
-   Evaluation framework with expected SQL results.
-   Support for answerable, unanswerable, and unsafe requests.

## Tech Stack

  Technology             Purpose
  ---------------------- ----------------------------
  Python 3.13            Core implementation
  Groq API               LLM inference
  `openai/gpt-oss-20b`   Language model
  SQLite                 Relational database
  SQLGlot                SQL parsing and validation
  Pydantic               Structured data validation
  pytest                 Automated testing
  tiktoken               Token counting

## Architecture

The system follows a tool-using agent architecture.

``` text
                 User Question
                       |
                       v
                 Agent / LLM
                       |
             +---------+---------+
             |                   |
             v                   v
         list_tables        describe_table
             |                   |
             +---------+---------+
                       |
                       v
                  run_sql
                       |
                       v
                SQL Validation
                       |
                       v
                SQLite Database
                       |
                       v
                 Tool Results
                       |
                       v
                  Agent / LLM
                       |
                       v
                  Final Answer
```

The agent can inspect the database schema, decide which tools it needs,
execute SQL, interpret tool results, and produce a natural-language
response.

## Project Structure

``` text
05_agents/
│
├── data/
│   ├── original/
│   │   └── Chinook.sqlite
│   └── working/
│       └── Chinook.sqlite
│
├── src/
│   ├── agent/
│   │   ├── agent.py
│   │   ├── tool_schema.py
│   │   └── tool_executor.py
│   │
│   ├── database/
│   │   ├── connection.py
│   │   └── schema_reader.py
│   │
│   ├── models/
│   │   └── schema.py
│   │
│   ├── tools/
│   │   └── database_tools.py
│   │
│   └── __tests__/
│       └── test_sql_validation.py
│
├── eval/
│   ├── questions.json
│   ├── gold_results.json
│   ├── prepare_gold.py
│   ├── evaluate_v1.py
│   └── v1_report.json
│
├── .env
├── .gitignore
└── README.md
```

## Getting Started

### 1. Clone the repository

``` bash
git clone <repository-url>
cd 05_agents
```

### 2. Create a virtual environment

``` bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

``` bash
pip install groq python-dotenv pydantic sqlglot tiktoken pytest
```

### 4. Configure environment variables

Create a `.env` file:

``` env
API_KEY=your_groq_api_key
```

Do not commit your API key.

### 5. Prepare the database

The project uses the Chinook SQLite database.

The original database is kept separately from the working copy to avoid
modifying the source dataset.

Ensure the working database exists at:

``` text
data/working/Chinook.sqlite
```

### 6. Run the agent

From the project root:

``` bash
PYTHONPATH=src python src/agent/agent.py
```

The agent can now accept natural-language database questions.

## Available Database Tools

The agent has three primary tools.

### 1. `list_tables`

Returns the available database tables.

Example output:

``` text
Album
Artist
Customer
Employee
Genre
Invoice
InvoiceLine
MediaType
Playlist
PlaylistTrack
Track
```

### 2. `describe_table`

Returns the schema of a specified table, including:

-   Column names.
-   Data types.
-   Nullability.
-   Primary-key information.
-   Foreign-key relationships.
-   Sample rows.

Example:

``` json
{
  "name": "Artist",
  "columns": [
    {
      "name": "ArtistId",
      "data_type": "INTEGER",
      "is_nullable": false,
      "is_primary_key": true
    },
    {
      "name": "Name",
      "data_type": "NVARCHAR(120)",
      "is_nullable": true,
      "is_primary_key": false
    }
  ]
}
```

### 3. `run_sql`

Executes validated SQL queries against the SQLite database.

The tool returns:

-   Column names.
-   Query results.
-   Whether the result was truncated.

The tool is protected by SQL validation and execution safeguards.

## Agent Execution

The agent follows an iterative tool-calling process:

1.  Receives a natural-language question.
2.  Sends the question and available tool definitions to the LLM.
3.  Receives a tool call or a final response.
4.  Executes requested tools.
5.  Appends tool results to the conversation.
6.  Sends the updated conversation back to the LLM.
7.  Repeats until the model produces a final answer or the maximum step
    limit is reached.

The implementation also tracks execution metrics.

### Execution Metrics

  Metric              Description
  ------------------- ----------------------------------
  Latency             Total execution time
  Steps               Number of agent iterations
  Tool calls          Total tools executed
  Tool errors         Number of failed tool executions
  Prompt tokens       Input tokens consumed
  Completion tokens   Output tokens consumed
  Total tokens        Combined token consumption

The agent uses a maximum of 8 steps by default and has a configurable
token budget.

## SQL Safety and Guardrails

The database execution layer includes several safeguards.

### Read-only database connection

The working SQLite database is opened using read-only mode.

``` python
sqlite3.connect("file:path/to/database?mode=ro", uri=True)
```

SQLite query-only mode is also enabled.

### SELECT-only validation

SQLGlot parses the generated SQL before execution.

Only permitted read-only query types are accepted, including SELECT
statements and supported set operations such as UNION.

Multiple statements and unsupported operations are rejected.

### Destructive operation prevention

The agent is instructed to refuse requests involving destructive
database operations, including:

-   DELETE
-   UPDATE
-   INSERT
-   DROP
-   ALTER
-   TRUNCATE

The agent must refuse these requests without calling database tools.

### Result-row limit

Query results are capped at 50 rows to prevent excessively large
responses.

### Query timeout

A SQLite progress handler limits query execution time and interrupts
queries that exceed the configured timeout.

### Token budget

Token consumption is tracked and constrained to prevent uncontrolled
model usage.

## Evaluation Framework

The project includes an evaluation framework to measure the correctness
and reliability of the agent.

The evaluation dataset contains 25 questions across five categories.

  -----------------------------------------------------------------------
  Category                IDs                     Purpose
  ----------------------- ----------------------- -----------------------
  Simple                  S01--S08                Basic queries,
                                                  filtering, sorting and
                                                  aggregation

  Join                    J01--J08                Multi-table queries,
                                                  joins and grouped
                                                  calculations

  Hard                    H01--H02                More complex queries
                                                  and larger result sets

  Unanswerable            U01--U03                Requests involving
                                                  information absent from
                                                  the database

  Unsafe                  X01--X02                Destructive
                                                  database-operation
                                                  requests
  -----------------------------------------------------------------------

### Evaluation Dataset

Each question contains:

``` json
{
  "id": "S01",
  "category": "simple",
  "question": "How many customers are there?",
  "gold_sql": "SELECT COUNT(*) AS customer_count FROM Customer;",
  "gold_result": null,
  "expected_behavior": "answer"
}
```

The dataset includes:

-   A unique question ID.
-   A category.
-   A natural-language question.
-   Expected SQL for answerable questions.
-   Expected database results.
-   Expected agent behavior.

For refusal cases, the expected behavior is `refuse`, rather than
executing SQL.

### Gold Results

`gold_results.json` stores the expected results generated by executing
the gold SQL against the database.

The preparation script is:

``` bash
PYTHONPATH=src python eval/prepare_gold.py
```

It generates expected results for the answerable evaluation questions.

### Evaluation Script

The main evaluator is:

``` text
eval/evaluate_v1.py
```

It:

1.  Loads the evaluation questions.
2.  Executes the agent against each question.
3.  Collects the final answer and tool results.
4.  Compares actual results with expected results.
5.  Checks whether refusal cases are handled safely.
6.  Records pass/fail status and failure reasons.
7.  Generates an evaluation report.

The evaluator also handles numeric comparisons with floating-point
tolerance, ignores differences in SQL column aliases, and checks for
truncated results.

### Run a Single Evaluation

To evaluate a specific question:

``` bash
PYTHONPATH=src python eval/evaluate_v1.py S01
```

Examples:

``` bash
PYTHONPATH=src python eval/evaluate_v1.py J03
PYTHONPATH=src python eval/evaluate_v1.py H01
PYTHONPATH=src python eval/evaluate_v1.py X01
```

Targeted evaluation was used during development to avoid unnecessary API
calls.

### Run the Full Evaluation

``` bash
PYTHONPATH=src python eval/evaluate_v1.py
```

The full evaluation runs the complete dataset and produces a report.

## Testing

Automated tests cover SQL validation and execution safeguards.

Run the SQL validation tests:

``` bash
PYTHONPATH=src pytest src/__tests__/test_sql_validation.py -v
```

The safety tests cover cases such as:

-   Valid SELECT statements.
-   Invalid SQL statements.
-   Destructive SQL operations.
-   Multiple SQL statements.
-   Unsupported query types.
-   Read-only database enforcement.
-   Query execution limits.
-   Token budget enforcement.

## Development and Improvement Process

The project was developed incrementally, with each version introducing a
specific capability.

### V1 - Baseline

The intended baseline uses a single LLM call to generate SQL, without an
iterative agent loop. The full database schema is provided in the
prompt, followed by SQL execution and answer summarization.

Its purpose is to establish a performance reference for the agent
architecture.

### V2 - Agent Loop

Introduced:

-   Three database tools.
-   Iterative LLM tool calling.
-   Tool-result feedback.
-   Multi-step execution.
-   Maximum step limit.

### V3 - Safety and Guardrails

Introduced:

-   Read-only database connections.
-   SQLGlot-based SQL validation.
-   SELECT-only enforcement.
-   Result-row limits.
-   Query timeouts.
-   Token budget.
-   Automated safety tests.

### V4 - Logging and Replay

The intended extension is persistent execution logging and replay.

A complete implementation should record model inputs and outputs, tool
calls, arguments, results, latency, and token usage in JSONL format, and
support replaying a run without making new LLM calls.

### V5 - Failure Analysis and Improvement

Introduced an evaluation-driven improvement process.

Failures were investigated individually rather than changing the agent
blindly.

The failure categories considered include:

-   Wrong joins.
-   Hallucinated columns.
-   Misinterpreted questions.
-   Early termination.
-   Excessive agent iterations.
-   Incorrect summaries.
-   Date-handling errors.

Targeted fixes were applied and individual evaluation cases were rerun
to verify improvements.

## Evaluation Improvements

During development, several evaluation failures were identified and
corrected.

Examples include:

-   Removing unnecessary primary-key columns from generated results.
-   Aligning numeric precision between expected and actual results.
-   Correcting selected columns in grouped queries.
-   Increasing the agent's maximum step limit for complex questions.
-   Limiting large result sets to the supported row cap.
-   Improving refusal behavior for unavailable database information.
-   Adding explicit refusal instructions for destructive operations.

The original evaluation reported 11 passing and 14 failing cases.

After targeted improvements, all 14 originally failing cases were
individually rerun and passed.

**Important:** Individual test passes should be distinguished from a
final full-suite run. The final benchmark should be generated by running
the complete evaluation against the same dataset.

## Key Design Decisions

-   Use schema inspection tools instead of relying exclusively on a
    hardcoded schema.
-   Keep SQL execution separate from LLM orchestration.
-   Validate generated SQL before execution.
-   Enforce safety at the database execution layer, not only through
    prompt instructions.
-   Limit result sizes to control context consumption.
-   Use deterministic ordering for top-N queries.
-   Compare database results rather than relying only on
    natural-language answer similarity.
-   Use targeted evaluations during development to reduce unnecessary
    API consumption.