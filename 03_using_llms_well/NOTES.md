# Using LLMs Well

These notes cover how to integrate Large Language Models (LLMs) into applications through APIs. The goal is to understand prompting, structured outputs, validation, tool calling, and the engineering practices needed to build reliable AI applications.

## Table of Contents

1. [API Call Anatomy](#1-api-call-anatomy)
2. [System Prompts vs User Prompts](#2-system-prompts-vs-user-prompts)
3. [Prompting Fundamentals](#3-prompting-fundamentals)
4. [Why Prompts Fail](#4-why-prompts-fail)
5. [Structured Outputs](#5-structured-outputs)
6. [Validating Outputs in Code](#6-validating-outputs-in-code)
7. [Tool Calling](#7-tool-calling)
8. [Designing Good Tools](#8-designing-good-tools)
9. [Streaming Responses](#9-streaming-responses)
10. [Errors and Limits](#10-errors-and-limits)
11. [Cost Basics](#11-cost-basics)

---

## 1. API Call Anatomy

An LLM API allows an application to send input to a model and receive a generated response.

A typical chat request contains messages with different roles.

### 1.1 Message Roles

| Role | Purpose |
|---|---|
| `system` | Provides high-level behavior and instructions where supported by the API. |
| `user` | Contains the user's input or request. |
| `assistant` | Represents the model's responses or previous assistant messages. |
| `tool` | Represents the result returned by a tool, in APIs that use this role. |

The exact roles and request format depend on the API. Some APIs use a developer role for application-level instructions.

### 1.2 Example API Request

A simplified chat-completions-style request might look like:

```json
{
  "model": "example-model",
  "messages": [
    {
      "role": "system",
      "content": "You are a helpful programming assistant."
    },
    {
      "role": "user",
      "content": "Explain what a REST API is."
    }
  ],
  "max_tokens": 200
}
```

This is an illustrative example, not a guarantee that every provider supports the same parameters.

### 1.3 Important Parameters

- **Model:** Specifies which model should process the request.
- **Messages:** Supplies the conversation and instructions.
- **Output token limit:** Restricts how much the model can generate. Parameter names vary by API.
- **Stop conditions:** Generation may stop when the model produces an end-of-turn token, reaches a configured stop sequence, or hits a token limit.
- **Temperature:** Controls the randomness of token selection in APIs that support it.

**Key takeaway:** An API call provides the model with instructions and input, configures generation, and returns a response.

---

## 2. System Prompts vs User Prompts

Both system instructions and user prompts influence the model, but they serve different purposes.

### System Instructions

Define the model's intended behavior, constraints, and role.

Example:

```text
You are a technical assistant.
Explain concepts clearly and use TypeScript examples.
Do not invent API behavior when uncertain.
```

### User Prompt

Contains the specific task the user wants completed.

Example:

```text
Explain how middleware works in Express.js.
```

### Combined Example

```text
System: You are a technical assistant who explains concepts using
short TypeScript examples.

User: Explain how middleware works in Express.js.
```

The system instructions establish the desired behavior; the user prompt supplies the task.

**Key takeaway:** Use system or developer instructions for reusable application behavior and user prompts for individual requests. Exact role names and instruction precedence depend on the API.

---

## 3. Prompting Fundamentals

A good prompt makes the task, context, constraints, and expected output clear.

### 3.1 Give Clear Instructions

**Vague prompt:**

```text
Tell me about databases.
```

**Improved prompt:**

```text
Explain relational databases to a beginner.
Cover tables, primary keys, and foreign keys.
Use a small PostgreSQL example and keep the explanation concise.
```

The improved prompt defines the audience, scope, example, and desired length.

### 3.2 Provide Context

Instead of asking:

```text
Fix this code.
```

Provide the code, the expected behavior, the actual error, and any relevant constraints.

More relevant context helps the model produce a useful answer.

### 3.3 Use Few-Shot Examples

**Few-shot prompting** provides examples of the expected input and output.

For example:

```text
Convert job titles into URL-friendly slugs.

Input: Backend Engineer
Output: backend-engineer

Input: Frontend Developer Intern
Output: frontend-developer-intern

Input: Senior Software Engineer
Output:
```

Examples help communicate the expected pattern without requiring a lengthy explanation.

### 3.4 Allow Reasoning Where Useful

For complex tasks, ask the model to analyze constraints, compare alternatives, or verify its result before responding.

For example:

```text
Analyze the time complexity of this algorithm.
Explain the main steps and provide the final complexity.
```

The objective is to obtain a well-supported answer, not necessarily a long explanation of every internal reasoning step.

**Key takeaway:** Clear instructions, relevant context, examples, and appropriate output constraints generally improve results.

---

## 4. Why Prompts Fail

Even a well-written prompt can produce an incorrect or incomplete response.

### Common Causes

**1. Ambiguity**

```text
Make this faster.
```

Faster execution, lower latency, and lower cost are different goals.

**2. Conflicting instructions**

```text
Explain everything in detail, but use only one sentence.
```

The model must reconcile competing requirements and may not satisfy both.

**3. Missing context**

Asking the model to fix a bug without providing the code or error message leaves it with insufficient information.

**4. Unsupported assumptions**

The model may assume a library version, database schema, or API behavior that differs from the actual application.

**5. Unclear output requirements**

Asking for structured data without specifying the expected fields can produce inconsistent results.

### How to Improve Prompts

- State the goal explicitly.
- Provide the relevant context.
- Specify constraints and expected output.
- Remove contradictory requirements.
- Include examples when the desired format is difficult to describe.
- Verify important claims rather than relying on confident wording.

**Key takeaway:** Prompting improves communication with the model, but it cannot guarantee correctness.

---

## 5. Structured Outputs

LLMs naturally generate text. Applications, however, often need predictable data that code can consume.

For example, a job discovery application might need:

```json
{
  "title": "Backend Engineer Intern",
  "company": "Example Technologies",
  "location": "Pune",
  "remote": false
}
```

This is easier to process than an unstructured paragraph describing the job.

### 5.1 Ask for JSON

A prompt might say:

```text
Extract the job details from the supplied text.

Return an object containing:
- title: string
- company: string
- location: string
- remote: boolean

Return only the requested data.
Use null for missing values where the schema permits it.
Do not invent missing information.
```

This communicates the desired structure, but a prompt alone does not guarantee valid JSON or correct values.

### 5.2 Define a Schema

A schema specifies the expected fields, types, and constraints.

For example:

```json
{
  "type": "object",
  "properties": {
    "title": {
      "type": "string"
    },
    "company": {
      "type": "string"
    },
    "location": {
      "type": ["string", "null"]
    },
    "remote": {
      "type": "boolean"
    }
  },
  "required": [
    "title",
    "company",
    "location",
    "remote"
  ],
  "additionalProperties": false
}
```

This example uses JSON Schema-style syntax. Support varies across providers and their structured-output implementations.

### 5.3 JSON Mode vs Structured Outputs

These are related but not identical.

- **JSON mode:** A provider feature that helps ensure the response is valid JSON, subject to its documented guarantees.
- **Schema-constrained structured output:** A provider feature that constrains the response to a specified structure, within the supported schema and API guarantees.
- **Prompt-only JSON:** An instruction asking the model to produce JSON without a dedicated output constraint.

Even schema-constrained output does not guarantee that the values are factually correct or appropriate for the task.

For example, valid JSON can still contain a nonexistent company name.

### 5.4 Why Structured Outputs Matter

They make it easier to:

- Store extracted information in a database.
- Pass model results between application components.
- Build predictable API responses.
- Reduce formatting errors.
- Validate data before using it.

**Key takeaway:** Structured outputs improve predictability, but applications must still validate and verify the returned data.

---

## 6. Validating Outputs in Code

Never assume that model output is safe or correct just because it looks valid.

**Validation** checks whether the output satisfies the application's expected structure and constraints.

For a TypeScript application, Zod is one option. For Python, Pydantic is commonly used.

### 6.1 Validate with Zod

Install Zod:

```bash
pnpm add zod
```

Define the schema:

```typescript
import { z } from "zod";

const JobSchema = z.object({
  title: z.string().min(1),
  company: z.string().min(1),
  location: z.string().nullable(),
  remote: z.boolean(),
}).strict();

type Job = z.infer<typeof JobSchema>;
```

This schema requires nonempty title and company strings, a nullable location, a boolean remote flag, and no unexpected properties.

### 6.2 Parse Model Output

```typescript
const rawOutput = {
  title: "Backend Engineer Intern",
  company: "Example Technologies",
  location: "Pune",
  remote: false,
};

const result = JobSchema.safeParse(rawOutput);

if (!result.success) {
  console.error(result.error.issues);
} else {
  const job: Job = result.data;
  console.log(job);
}
```

`safeParse()` returns a success or failure result instead of throwing a validation exception.

In a real application, `rawOutput` must first be obtained from the model response. If the provider returns JSON as a string, parse it before validating it.

### 6.3 Validation vs Correctness

Validation can establish that:

- Required fields exist.
- Values have the expected types.
- Strings meet specified constraints.
- Unexpected properties are rejected.

It cannot independently establish that:

- A company actually exists.
- A job opening is still active.
- A salary is accurate.
- A URL belongs to the claimed company.

These require additional checks, such as trusted sources or database lookups.

### 6.4 Handle Failures and Retries

A practical workflow is:

1. Request structured output.
2. Parse the response if necessary.
3. Validate it against the schema.
4. If validation fails, inspect the error.
5. Retry with corrective feedback when appropriate.
6. Stop after a bounded number of attempts.
7. Return a controlled error if the output remains invalid.

Conceptually:

```typescript
for (let attempt = 0; attempt < 3; attempt++) {
  const response = await generateJobData();

  const result = JobSchema.safeParse(response);

  if (result.success) {
    return result.data;
  }

  // A real implementation can provide concise validation feedback
  // before retrying.
}

throw new Error("Could not generate valid job data");
```

This is a simplified illustration. A production implementation should define how generation failures, parsing failures, and validation failures are handled separately.

Retries should be bounded because they increase latency and cost. They also cannot guarantee that the model will eventually produce valid output.

**Key takeaway:** The model proposes data; application code decides whether that data satisfies the application's requirements.

---

## 7. Tool Calling

An LLM generates text, but it cannot automatically execute arbitrary application code.

**Tool calling** allows the model to request that the surrounding application execute a defined function.

For example, a job-tracking assistant might need to search a database for the user's saved jobs.

### 7.1 The Tool-Calling Flow

```mermaid
flowchart TD
    A["User asks a question"]
    B["Application sends prompt and tool definitions"]
    C["LLM requests a tool call"]
    D["Application validates the request"]
    E["Application executes the function"]
    F["Tool result is returned to the LLM"]
    G["LLM generates a final response"]

    A --> B --> C --> D --> E --> F --> G

    style C fill:#fef3c7,stroke:#d97706,color:#92400e
    style E fill:#dcfce7,stroke:#16a34a,color:#14532d
    style G fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
```

The important distinction is that **the model requests the tool; the application executes it**.

### 7.2 Example Tool Definition

A provider-neutral conceptual definition might look like:

```json
{
  "name": "search_jobs",
  "description": "Search jobs saved by the current user.",
  "parameters": {
    "query": "string",
    "limit": "integer"
  }
}
```

Actual tool schemas depend on the provider and API.

Suppose the user asks:

```text
Find my five most recent backend internship applications.
```

The model might request:

```json
{
  "query": "backend internship",
  "limit": 5
}
```

The application then validates the arguments, queries the database, and returns the results.

The model can use those results to generate a natural-language response.

### 7.3 Why Tool Calling Matters

Tools allow an LLM-based application to:

- Query databases.
- Search external sources.
- Call APIs.
- Perform calculations.
- Create or update application records.
- Retrieve information that was not included in the original prompt.

Tool calling does not inherently make an operation safe. The application must enforce permissions, validate arguments, handle errors, and control side effects.

For sensitive or irreversible operations, explicit confirmation may be appropriate.

**Key takeaway:** Tool calling connects language-model capabilities with real application functionality through controlled interfaces.

---

## 8. Designing Good Tools

The model selects tools based partly on the tool descriptions and the conversation context. Poorly designed tools make it harder for the model to choose and use them correctly.

### 8.1 Use Clear Names

**Vague:**

```text
process_data
```

**Specific:**

```text
search_saved_jobs
```

A good name communicates the tool's purpose.

### 8.2 Write Descriptive Instructions

Weak description:

```text
Gets jobs.
```

Better description:

```text
Search jobs saved by the currently authenticated user.
Use this tool when the user asks to find or filter their saved jobs.
The query supports matching job titles and descriptions.
The limit must be between 1 and 20.
```

The description explains what the tool does, when to use it, and its constraints.

### 8.3 Define Precise Parameters

Avoid vague parameters such as:

```json
{
  "data": "string"
}
```

Prefer explicit parameters:

```json
{
  "query": "string",
  "status": "Applied | Interview | Offer | Rejected",
  "limit": "integer"
}
```

In an actual tool schema, use the provider-supported types and enum syntax rather than the illustrative notation above.

Precise parameters help the model generate more predictable arguments.

### 8.4 Return Predictable Results

A tool should return a consistent structure.

For example:

```json
{
  "jobs": [
    {
      "title": "Backend Engineer Intern",
      "company": "Example Technologies",
      "status": "Interview"
    }
  ],
  "count": 1
}
```

Consistent results make it easier for the model to interpret the tool response.

Errors should also have predictable representations so the application can distinguish between successful results, empty results, and failures.

### 8.5 Apply Security Checks in the Application

Never rely on the model to enforce authorization.

For example, a tool that searches saved jobs should derive the user identity from the authenticated session rather than trusting a user ID supplied by the model.

The application should:

- Validate all arguments.
- Enforce authentication and authorization.
- Limit expensive operations.
- Handle errors and timeouts.
- Require confirmation when appropriate.
- Avoid exposing secrets or unnecessary personal data.

**Key takeaway:** Good tools have clear names, precise descriptions, typed parameters, predictable results, and application-enforced security.

---

## 9. Streaming Responses

Without streaming, an application may wait for the complete response before displaying it.

**Streaming** allows the application to receive and display output incrementally as the model generates it.

### Without Streaming

```text
Request → Wait → Complete response appears
```

### With Streaming

```text
Request → First token → More tokens → Complete response
```

### Why Streaming Matters

- **Lower perceived latency:** Users see the response begin sooner.
- **Better interaction:** Long responses can appear progressively.
- **Progress feedback:** The interface can indicate that generation is underway.

Streaming does not necessarily reduce the total time or token cost required to generate the response.

Applications must also handle interrupted streams, network errors, cancellation, and incomplete output.

**Key takeaway:** Streaming improves responsiveness by delivering generated content incrementally.

---

## 10. Errors and Limits

LLM APIs can fail for reasons unrelated to prompt quality. Reliable applications must handle operational failures.

### 10.1 Common Errors

| Error | Meaning | Typical response |
|---|---|---|
| Rate limit | Too many requests in a given period | Back off and retry when appropriate |
| Timeout | The request took too long | Retry within a bounded policy if safe |
| Server error | The provider encountered a problem | Retry transient failures with backoff |
| Invalid request | The request contains unsupported or invalid parameters | Correct the request |
| Malformed output | The response cannot be parsed or validated | Reject it and handle or retry |
| Context limit exceeded | The request exceeds supported context limits | Reduce or restructure the input |

### 10.2 Exponential Backoff

**Exponential backoff** increases the delay between retry attempts.

For example:

```text
Attempt 1 → Wait 1 second
Attempt 2 → Wait 2 seconds
Attempt 3 → Wait 4 seconds
```

Real implementations often add random jitter to avoid many clients retrying simultaneously.

### 10.3 Retry Carefully

- Retry transient failures, not every error.
- Respect provider retry guidance and `Retry-After` headers when available.
- Set maximum attempts and an overall deadline.
- Avoid retrying invalid requests without fixing them.
- Be careful with operations that may have side effects.
- Use idempotency mechanisms where supported and appropriate.

Retries can increase latency and cost, so they should be bounded.

**Key takeaway:** Reliable AI applications handle failure explicitly instead of assuming every request succeeds.

---

## 11. Cost Basics

LLM API costs often depend on the number and type of tokens processed.

### 11.1 Input vs Output Tokens

- **Input tokens:** Instructions, messages, context, tool definitions, and other input supplied to the model.
- **Output tokens:** Tokens generated by the model.

Pricing varies by provider, model, and API feature.

A useful conceptual formula is:

```text
Total cost =
    input token cost
    + output token cost
    + applicable additional charges
```

### 11.2 Why Long Prompts Cost More

Long prompts may contain:

- Repeated system instructions.
- Large conversation histories.
- Irrelevant retrieved documents.
- Excessively long tool descriptions.
- Unnecessary examples.

These increase input token usage and may also increase processing time.

### 11.3 Prompt Caching

Some providers support **prompt caching**, which can reduce the cost or processing time of repeated input prefixes.

For example, an application may repeatedly send the same system instructions and tool definitions while only the user's question changes.

Caching behavior, eligible content, minimum token requirements, and discounts depend on the provider.

### 11.4 Practical Cost Controls

- Keep prompts focused.
- Retrieve only relevant documents.
- Limit unnecessary conversation history.
- Set suitable output limits.
- Choose models appropriate for the task.
- Cache reusable results when safe.
- Track token usage and cost per request.

**Key takeaway:** Efficient context management improves cost control and can also improve response quality.

---

## Summary

The key concepts in this stage are:

- **API calls** provide input, instructions, and generation settings.
- **Prompting** communicates the task and desired behavior.
- **Structured outputs** make model responses easier to consume programmatically.
- **Validation** checks whether outputs meet application requirements.
- **Tool calling** lets the model request external functionality.
- **Tool design** makes those capabilities easier to select and use correctly.
- **Streaming** improves perceived responsiveness.
- **Error handling** makes integrations more resilient.
- **Cost management** keeps applications efficient.

The central principle is that **an LLM response should be treated as an input to your application, not automatically as a trusted result**.

Reliable systems combine model capabilities with validation, controlled tools, authorization, error handling, and testing.