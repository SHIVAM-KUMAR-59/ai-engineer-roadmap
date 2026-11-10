# Stage 6: Evals and Observability

## Table of Contents

1. [Why Evals Exist](#1-why-evals-exist)
2. [Dataset Design](#2-dataset-design)
3. [Metrics](#3-metrics)
4. [Scoring Methods](#4-scoring-methods)
5. [LLM as Judge](#5-llm-as-judge)
6. [Regression Testing](#6-regression-testing)
7. [Error Analysis](#7-error-analysis)
8. [Tracing](#8-tracing)
9. [Operational Metrics](#9-operational-metrics)
10. [Production Monitoring](#10-production-monitoring)
11. [Evaluating Retrieval and Generation Separately](#11-evaluating-retrieval-and-generation-separately)

## 1. Why Evals Exist

### Measuring vs. Eyeballing

Eyeballing means manually testing a few inputs and deciding whether the output looks correct.

This is useful during early development, but it becomes unreliable as the system grows because:

- You cannot consistently evaluate hundreds of test cases manually.
- Small regressions can go unnoticed.
- Different people may judge the same output differently.
- A system may perform well on a few examples but fail on less common inputs.

Evaluations (evals) provide a systematic way to measure how well an AI system performs against defined expectations.

For example, consider a document QA application. Instead of asking five questions and deciding that the answers look good, create a dataset of questions with expected answers and evaluate the system against them.

### Eval-Driven Development

Eval-driven development means using evaluations throughout development rather than treating testing as the final step.

A typical workflow:

- Create an evaluation dataset.

- Run the current system against it.
- Measure performance.
- Identify failure cases.
- Improve the system. ## Run the same evaluation again.
- Check whether performance improved without breaking existing behavior.

The evaluation dataset becomes a feedback loop for development.

## 2. Dataset Design

An evaluation is only as useful as the dataset used to measure the system.

A small or poorly designed dataset can make a weak system appear reliable.

### Coverage Across Question Types

The dataset should represent the different situations the system will encounter.

For a **RAG** application, include:

| Question type        | Example                                                 |
| -------------------- | ------------------------------------------------------- |
| Direct factual       | What is a primary key?                                  |
| Multi-hop            | How does a foreign key relate to referential integrity? |
| Specific terminology | What is a multicolumn index?                            |
| Numerical            | What is the default connection limit?                   |
| Unanswerable         | What is the PostgreSQL licensing cost?                  |
| Ambiguous            | How do indexes work?                                    |
| Context-dependent    | What happens when a referenced row is deleted?          |

This prevents the evaluation from measuring only one type of question.

### Training, Development, and Test Sets

Keep different datasets for different purposes.

- Development set: Used frequently while improving the system.
- Test set: Used to measure final performance on unseen examples.
- Production samples: Real user queries collected after deployment.

A held-out test set should not be used for routine tuning.

If you repeatedly modify the system based on test-set results, you gradually overfit to that dataset.

### Avoiding Overfitting to Your Own Tests

Suppose your **RAG** system fails on a question about multicolumn indexes.

You modify the retrieval logic specifically to make that question pass.

If you keep doing this for every test question, the system may become optimized for your evaluation dataset rather than real-world queries.

To reduce this risk:

- Keep a held-out test set.
- Include questions written by someone other than the developer.
- Add representative production queries.
- Avoid modifying the test set based on individual failures.
- Periodically introduce fresh evaluation examples.

## 3. Metrics

Metrics convert system behavior into measurable results.

Different systems require different metrics.

### Exact Match

Exact match checks whether the predicted output is identical to the expected output.

Example:

` expected = *PostgreSQL*predicted = *PostgreSQL*score = expected == predicted `

Result: `True`

Exact match is useful for structured outputs, classification, and deterministic tasks.

However, it is often too strict for natural language because multiple answers can express the same meaning.

### Execution Match

Execution match checks whether the generated output produces the expected result when executed.

Example:

A text-to-**SQL** system generates:

```sql 
SELECT name FROM users WHERE age > 18;
```

Instead of comparing the **SQL** string directly, execute it and compare its result with the expected result.

Two different **SQL** queries may be semantically equivalent even if their strings differ.

Execution match is useful for:

- Text-to-**SQL** systems
- Code generation
- Mathematical programs
- Query generation

Only execute generated code or queries in an appropriately isolated and restricted environment.

### Rubric Scores

A rubric defines criteria for evaluating subjective outputs.

For example, a **RAG** answer could be evaluated on:

| Criterion            | Score |
| -------------------- | ----- |
| Factual correctness  | 1–5   |
| Relevance            | 1–5   |
| Completeness         | 1–5   |
| Citation correctness | 1–5   |
| Groundedness         | 1–5   |

A rubric makes subjective evaluation more consistent.

### Pass\@k

Pass\@k measures whether at least one of `k` generated attempts passes the evaluation.

For example, if a coding model generates five solutions and at least one passes all tests, the sample counts as successful for pass\@5.

A commonly used estimator is:

`pass@k = 1 - C(n-c, k) / C(n, k)`

Where:

- `n` = total generated samples
- `c` = number of correct samples
- `k` = number of attempts considered

Pass\@k is useful for code generation and other tasks where multiple attempts are allowed.

### Why Run Non-Deterministic Systems Multiple Times?

**LLM** outputs can vary because of:

- Sampling and temperature
- Model-level nondeterminism
- External tool responses
- Retrieval variations
- Changing external data

A system that succeeds once may fail on another run.

For non-deterministic systems, run the same evaluation several times and report:

- Average score
- Minimum and maximum score
- Standard deviation, when useful
- Failure frequency

This gives a more reliable picture than a single run.

## 4. Scoring Methods

There are three common ways to evaluate AI outputs.

### 1. Code-Based Checks

Use deterministic code to evaluate outputs.

Examples:

- **JSON** schema validation
- Exact string matching
- **SQL** execution results
- Unit tests
- Required field validation
- Citation ID existence checks

Example:

```python
from pydantic import BaseModel
class Response(BaseModel):
    answer: str
    confidence: float
    sources: list[str]
```

The generated response can be validated against the schema.

Best suited for: Structured outputs, deterministic tasks, code, **SQL**, and format validation.

### 2. LLM-as-Judge

Use another language model to evaluate the generated response.

For example, provide the judge with:

- User question
- Reference answer
- Generated answer
- Evaluation criteria

Ask it to score factual correctness, relevance, and completeness.

Best suited for: Natural language responses where exact matching is insufficient.

### 3. Human Review

A human evaluates the output using a defined rubric.

Human review is particularly useful when:

- The evaluation requires domain expertise.
- The output has important consequences.
- The evaluation criteria are subjective.
- Automated judges are unreliable.

Best suited for: High-stakes applications, ambiguous outputs, and calibrating automated evaluation.

A practical evaluation system often combines all three methods.

## 5. LLM-as-Judge

**LLM**-as-judge is useful because natural language outputs are difficult to evaluate using deterministic rules alone.

However, the judge is itself an AI model and can make mistakes.

### Prompt Design

A good judge prompt should clearly define:

1. The evaluation task.
2. The criteria.
3. The scoring scale.
4. The expected output format.
5. Instructions for handling insufficient information.

Example:

You are evaluating an AI-generated answer.

Question: What is a primary key?

Reference answer: A primary key uniquely identifies each row in a table.

Generated answer: A primary key is a column or set of columns that uniquely identifies a row.

Evaluate the generated answer on: 
- Factual correctness
- Relevance
- Completeness
```json
Return JSON:
{
    correctness: 1-5,
    relevance: 1-5,
    completeness: 1-5,
    reason: "Brief explanation"
}
```

### Known LLM Judge Biases

1\. Position bias

The judge may prefer whichever answer appears first or last.

Mitigation:

- Randomize answer order.
- Evaluate again with the order reversed.
- Compare the results.

2\. Verbosity bias

The judge may prefer longer answers because they appear more detailed.

Mitigation:

- Explicitly instruct the judge to prioritize correctness over length.
- Penalize irrelevant information.

3\. Self-preference bias

A model may prefer outputs generated by itself or by models with similar behavior.

Mitigation:

- Use a different model as the judge where possible.
- Compare automated scores with human evaluations.

### Calibrating the Judge Against Human Labels

Before trusting an **LLM** judge:

- Collect a representative set of outputs.

- Ask humans to evaluate them using the same rubric.
- Ask the LLM judge to evaluate those outputs. 
- Compare the scores. 
- Investigate disagreements.
-  Refine the judge prompt or rubric.

The goal is not to make the judge agree with humans on every example, but to establish that its evaluations are sufficiently consistent and useful.

## 6. Regression Testing

Regression testing checks whether a new change breaks behavior that previously worked.

Every modification to an AI application can affect existing functionality.

For example:

- Changing the embedding model may affect retrieval.
- Changing chunk size may affect context quality.
- Changing the prompt may affect answer generation.
- Changing the model may affect output structure.
- Changing tool definitions may affect agent behavior.

### Running the Suite on Every Change

Maintain a fixed evaluation suite and run it whenever you modify important components.

Example:

```
Code change
    |
    v
Run evaluation dataset
    |
    v
Calculate metrics
    |
    v
Compare with baseline
    |
    v
Pass or investigate regression
```

### Comparing Against a Baseline

A baseline is the performance recorded before making a change.

Example:

| Metric              | Baseline | New version |
| ------------------- | -------- | ----------- |
| Retrieval Recall\@5 | 0.82     | 0.88        |
| Answer correctness  | 0.85     | 0.83        |
| Citation accuracy   | 0.91     | 0.94        |
| Average latency     | 1.8s     | 2.1s        |

The new version improves retrieval and citations but slightly reduces answer correctness and increases latency.

This makes trade-offs visible.

### Setting Thresholds

Define acceptable minimum performance levels.

Example:

` THRESHOLDS = {    retrieval_recall_at_5: 0.80,    answer_correctness: 0.85,    citation_accuracy: 0.90,} `

A change should not be accepted simply because one metric improved.

Check whether important metrics remain within acceptable limits.

## 7. Error Analysis

Metrics tell you how well the system performs.

Error analysis tells you why it fails.

### Labeling Failures

For every failed evaluation, assign a failure category.

For a **RAG** system:

| Failure category   | Description                                                |
| ------------------ | ---------------------------------------------------------- |
| Retrieval failure  | Relevant information was not retrieved.                    |
| Context failure    | Retrieved information was incomplete or poorly structured. |
| Generation failure | The model misunderstood or misused the context.            |
| Hallucination      | The model generated unsupported information.               |
| Citation failure   | The answer referenced incorrect sources.                   |
| Formatting failure | The output did not follow the expected format.             |
| Abstention failure | The model answered when it should have abstained.          |

### Counting Failure Causes

Suppose you evaluate **100** questions.

| Failure category   | Count |
| ------------------ | ----- |
| Retrieval failure  | 25    |
| Generation failure | 12    |
| Hallucination      | 8     |
| Citation failure   | 5     |
| Formatting failure | 3     |

Retrieval is responsible for the largest number of failures.

This suggests that improving retrieval may have a greater impact than modifying the generation prompt.

### Fix the Most Common Failure First

Use this process:

## Collect failed examples.

## Categorize each failure. ## Count the categories. ## Identify the most frequent cause. ## Fix that component. ## Run the evaluation suite again.

Avoid making multiple unrelated changes at once. Otherwise, it becomes difficult to understand which change improved or degraded performance.

## 8. Tracing

Tracing helps you understand what happened during an individual AI application run.

This is especially important in multi-step agents and **RAG** pipelines.

### Step Logs

A step log records individual operations.

For example, a **RAG** application might produce:

```
Request received
    |
    v
Query embedding generated
    |
    v
Vector search completed
    |
    v
Top 5 chunks retrieved
    |
    v
Context constructed
    |
    v
LLM generation completed
    |
    v
Response returned
```

Each step should record useful information such as:

- Input and output
- Timestamp
- Duration
- Status
- Errors
- Relevant metadata

Avoid logging secrets, **API** keys, or unnecessary personal information.

### Spans

A span represents an individual operation within a trace.

A trace represents the complete execution of a request.

For example:

```
Trace: request_123
|
|-- Span: query_embedding
|
|-- Span: vector_search
|
|-- Span: context_construction
|
|-- Span: llm_generation
|
|-- Span: response_validation
```

Spans help identify which operation is responsible for latency or failure.

### Replaying a Run

Replaying means reconstructing a previous execution using its recorded inputs and configuration.

For example, if an agent selected the wrong tool, you can inspect:

- Original user request
- Model output
- Tool selected
- Tool arguments
- Tool response
- Final answer

This helps reproduce and debug failures.

Exact replay may not always be possible because models, external APIs, and external data can change.

## 9. Operational Metrics

Evaluation metrics measure output quality.

Operational metrics measure how the system behaves in production.

### Latency

Latency is the time taken to process a request.

Measure:

- Total request latency
- Retrieval latency
- Model generation latency
- Tool execution latency

Useful percentiles include:

- p50: Median latency.
- p95: 95% of requests complete within this duration.
- p99: 99% of requests complete within this duration.

Average latency alone can hide slow requests.

### Token Usage

Track:

- Input tokens
- Output tokens
- Total tokens
- Tokens per request
- Tokens per user or workflow

Token usage affects both cost and performance.

### Cost

Track the cost of each request and workflow.

For example:

```
Total request cost =
    embedding cost
    + LLM input cost
    + LLM output cost
    + tool/API cost
```

Monitor average cost per request and total spending over time.

### Tool-Error Rate

For an agent that uses external tools:

`Tool error rate = failed tool calls / total tool calls`

Track failures such as:

- **API** timeouts
- Invalid arguments
- Authentication errors
- Rate limits
- Unexpected tool responses

A system may generate good answers when tools work but fail frequently because of unreliable integrations.

## 10. Production Monitoring

Offline evaluations are performed using a controlled dataset.

Production monitoring observes how the application behaves with real users and real inputs.

### Sampling Live Traffic

You do not necessarily need to evaluate every production request.

Instead, sample a representative portion of traffic.

For sampled requests, inspect:

- User query
- Retrieved documents
- Generated answer
- Tool calls
- Latency
- Token usage
- Errors

Sampling helps control evaluation costs.

### User Feedback

Collect feedback through mechanisms such as:

- Thumbs up/down
- Explicit ratings
- Reported incorrect answers
- Support tickets
- User corrections

User feedback can reveal failure cases that were missing from the original evaluation dataset.

However, feedback is often biased because users are more likely to report particularly good or bad experiences.

### Drift

Drift occurs when the data or behavior encountered in production changes over time.

Examples:

Input drift: Users start asking questions about topics that were not present in the original dataset.

Retrieval drift: The document collection changes, affecting which chunks are retrieved.

Behavior drift: Model or prompt changes cause different response patterns.

Performance drift: Latency, error rates, or answer quality gradually deteriorate.

Monitor production behavior and periodically add representative real-world examples to your evaluation dataset.

## 11. Evaluating Retrieval and Generation Separately

This is particularly important for **RAG** applications.

A **RAG** pipeline has two major stages:

## Retrieval: Finding relevant information.

## Generation: Producing an answer using the retrieved information.

If you evaluate only the final answer, you cannot easily determine which stage caused a failure.

### Retrieval Evaluation

Retrieval evaluation checks whether the system finds the relevant documents or chunks.

Common metrics:

- **Recall@k:** Measures how many relevant documents appear in the top `k` retrieved results.

  `Recall@k = Relevant documents in top k / Total relevant documents`

- **Precision@k:** Measures how many of the retrieved top `k` documents are relevant.

  `Precision@k = Relevant documents in top k / k`

- **Mean Reciprocal Rank (MRR):** Measures how highly the first relevant result appears.

  `RR = 1 / Rank of the first relevant result`

  `MRR = Sum of reciprocal ranks / Number of queries`

**Example:**

Suppose the first relevant document appears at rank 2:

`RR = 1 / 2 = 0.5`

If the first relevant result appears at rank 1:

`RR = 1 / 1 = 1.0`

A higher **MRR** indicates that relevant results tend to appear earlier.

### Generation Evaluation

Generation evaluation checks whether the model produces a correct and grounded answer using the retrieved context.

Common evaluation criteria:

| Criterion         | What it measures                                  |
| ----------------- | ------------------------------------------------- |
| Correctness       | Is the answer factually correct?                  |
| Faithfulness      | Is the answer supported by the retrieved context? |
| Relevance         | Does the answer address the question?             |
| Completeness      | Does it cover the necessary information?          |
| Citation accuracy | Do citations support the associated claims?       |

### Why Separate Them?

Consider this example:

User asks:

"How does PostgreSQL handle multicolumn indexes?"

The retriever returns irrelevant chunks.

The **LLM** then generates an incorrect answer.

There are two possible problems:

- Retrieval failure: Relevant documentation was not retrieved.
- Generation failure: The model did not use the available context correctly.

If relevant chunks were never retrieved, changing the generation prompt is unlikely to solve the underlying problem.

Evaluate both stages independently:

```
User Query
    |
    v
Retrieval Evaluation
    |
    |-- Are relevant chunks retrieved?
    |
    v
Generation Evaluation
    |
    |-- Is the answer correct and grounded?
    |
    v
Final Evaluation
```

For your Docs QA project, maintain separate retrieval and generation evaluation results.

## 12. Common Evaluation Pitfalls

### 1. Data Contamination

Data contamination happens when evaluation examples or their answers unintentionally become part of the system's training, tuning, or development process.

This can make evaluation results look better than actual performance.

Avoid it by:

- Keeping held-out examples separate.
- Tracking dataset versions.
- Avoiding accidental inclusion of test answers in prompts or retrieval data.

### 2. Tuning on the Test Set

Repeatedly changing the system based on test-set failures turns the test set into another development set.

Avoid it by:

- Using a development set for iteration.
- Keeping the final test set untouched.
- Introducing fresh test examples periodically.

### 3. Flaky Tests

A flaky test sometimes passes and sometimes fails without any intentional code change.

Common causes:

- **LLM** nondeterminism
- External **API** instability
- Uncontrolled test data
- Timeouts
- Unstable tool responses

Avoid it by:

- Mocking external dependencies where appropriate.
- Running non-deterministic evaluations multiple times.
- Setting reasonable timeouts.
- Recording model and prompt versions.

### 4. Metric Gaming

Metric gaming happens when a system is optimized to improve a metric without genuinely improving the desired behavior.

Example:

A system is evaluated using answer length as a proxy for completeness.

The model starts generating longer answers, but the answers become repetitive and less useful.

Avoid it by:

- Using multiple complementary metrics.
- Reviewing actual failure examples.
- Including human evaluation.
- Checking whether metric improvements translate into better user outcomes.

## Stage 6 Summary

By the end of this stage, you should understand how to evaluate and monitor an AI application systematically.

| Area               | What you should be able to do                           |
| ------------------ | ------------------------------------------------------- |
| Eval design        | Build representative evaluation datasets                |
| Metrics            | Measure correctness, retrieval quality, and reliability |
| Scoring            | Use code checks, LLM judges, and human review           |
| Judge calibration  | Compare automated evaluations against human labels      |
| Regression testing | Detect performance degradation after changes            |
| Error analysis     | Categorize failures and prioritize fixes                |
| Tracing            | Inspect individual application executions               |
| Observability      | Track latency, tokens, costs, and tool errors           |
| Monitoring         | Detect production issues and drift                      |
| RAG evaluation     | Evaluate retrieval and generation independently         |

Practical outcome: You should be able to build an evaluation pipeline for your Docs QA application that measures retrieval quality, answer correctness, citation accuracy, latency, and cost—and detects regressions whenever you change the system.