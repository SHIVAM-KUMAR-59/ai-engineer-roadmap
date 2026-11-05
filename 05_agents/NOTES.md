# Agents

## Table of Contents

1. [What Is an Agent?](#1-what-is-an-agent)
2. [Workflows vs Agents](#2-workflows-vs-agents)
3. [The Agent Loop](#3-the-agent-loop)
4. [Tool Design](#4-tool-design)
5. [Planning Patterns](#5-planning-patterns)
6. [Memory](#6-memory)
7. [Context Management](#7-context-management)
8. [Failure Modes](#8-failure-modes)
9. [Guardrails](#9-guardrails)
10. [Idempotency and Side Effects](#10-idempotency-and-side-effects)
11. [Observability](#11-observability)
12. [When Not to Build an Agent](#12-when-not-to-build-an-agent)

---

## 1. What Is an Agent?

An AI agent is an LLM-based system that can decide what action to take, execute that action using tools, observe the result, and decide what to do next.

A normal LLM interaction looks like this:

1. User sends a message.
2. LLM generates a response.
3. Interaction ends.

An agent interaction is different:

1. User provides a goal.
2. LLM decides what action is needed.
3. LLM requests a tool call.
4. The application executes the tool.
5. The result is sent back to the LLM.
6. LLM decides whether another action is needed.
7. The process continues until the task is complete.

The important difference is that an agent operates in a loop rather than generating a single response.

### Example

Suppose a user asks:

"Find the latest PostgreSQL documentation about indexes and summarize the changes."

An agent might:

1. Search for the latest PostgreSQL documentation.
2. Open relevant pages.
3. Extract information about indexes.
4. Identify important changes.
5. Summarize the findings.
6. Return the final answer with sources.

The LLM decides which actions to take based on the results it receives.

### Core Components of an Agent

| Component | Responsibility |
|---|---|
| LLM | Decides what to do next |
| Tools | Perform external actions |
| State | Stores information about the current task |
| Memory | Retains useful information |
| Loop | Repeats actions and observations |
| Stop condition | Determines when execution should end |

**Key idea:** An agent is not simply an LLM with tools. It is a system that uses an LLM to decide and execute multiple steps toward a goal.

---

## 2. Workflows vs Agents

Not every AI application needs an agent.

There are two common ways to structure an AI system:

- Workflows: predefined sequences of steps.
- Agents: dynamically selected actions based on the current situation.

### Workflows

A workflow follows a fixed execution path.

For example, a document-processing system:

1. Receive a document.
2. Extract its text.
3. Split it into chunks.
4. Generate embeddings.
5. Store the embeddings.
6. Return a completion message.

Every document follows the same sequence.

```text
Input
  |
  v
Extract Text
  |
  v
Chunk Document
  |
  v
Generate Embeddings
  |
  v
Store in Database
  |
  v
Complete
```

The application controls the execution order.

### Agents

An agent chooses its next action dynamically.

For example, a research agent might:

1. Search for information.
2. Evaluate the search results.
3. Decide that more information is needed.
4. Search another source.
5. Compare the findings.
6. Generate a final answer.

The execution path depends on the observations made during the task.

### Comparison

| Feature | Workflow | Agent |
|---|---|---|
| Execution | Predefined | Dynamic |
| Control | Application | LLM decisions |
| Predictability | High | Lower |
| Complexity | Usually lower | Usually higher |
| Debugging | Easier | More difficult |
| Cost | More predictable | Can vary |
| Best for | Repetitive tasks | Tasks requiring decisions |

### When Should You Use Each?

Use a workflow when:

- The steps are known in advance.
- The task follows a predictable sequence.
- Deterministic execution is important.
- Latency and cost need to be controlled.

Use an agent when:

- The next action depends on previous results.
- The task requires multiple decisions.
- The number of steps cannot be determined beforehand.
- Different situations require different tools.

**Important:** A fixed workflow is usually preferable when it can solve the problem. Agents introduce additional complexity and should be used only when dynamic decision-making provides real value.

---

## 3. The Agent Loop

The agent loop is the central mechanism behind an agent.

It allows the LLM to repeatedly choose actions, observe their results, and decide what to do next.

### How the Loop Works

```text
             User Request
                  |
                  v
             Call LLM
                  |
                  v
          Does LLM request a tool?
              /         \
            Yes          No
             |            |
             v            v
        Execute Tool   Final Answer
             |
             v
       Get Tool Result
             |
             v
      Append Result to
       Conversation
             |
             v
          Call LLM
             |
             v
          Repeat
```

### Step-by-Step Execution

**Step 1: Call the model**

Send the user's request and the current conversation history to the LLM.

**Step 2: Inspect the response**

The model can return either:

- A normal text response.
- A tool call requesting an action.

**Step 3: Execute the requested tool**

If the model requests a tool, the application executes it.

For example:

```json
{
  "tool": "search_documents",
  "arguments": {
    "query": "PostgreSQL indexing"
  }
}
```

**Step 4: Append the result**

The application adds the tool's output to the conversation history.

```text
User: Find information about PostgreSQL indexes.

Assistant: Calling search_documents.

Tool: Found 5 relevant documents.

Assistant: ...
```

**Step 5: Call the model again**

The LLM receives the updated conversation and decides what to do next.

It might request another tool or generate the final answer.

**Step 6: Check the stop condition**

The loop ends when:

- The model returns a final response.
- The maximum number of steps is reached.
- The task exceeds its time or cost budget.
- An unrecoverable error occurs.
- The application explicitly terminates execution.

### Why Is a Stop Condition Important?

Without a stop condition, an agent could continue making tool calls indefinitely.

For example:

```text
Search -> No useful result
Search again -> No useful result
Search again -> No useful result
Search again -> No useful result
...
```

A production agent should have explicit limits.

**Key idea:** The application owns the execution loop. The LLM requests actions, but the application decides whether and how those actions are executed.

---

## 4. Tool Design

Tools allow an agent to interact with external systems.

Examples include:

- Searching documents.
- Querying databases.
- Sending emails.
- Creating calendar events.
- Reading files.
- Calling APIs.
- Updating records.

The quality of an agent depends heavily on how its tools are designed.

### What Makes a Good Tool?

A tool should have:

1. A clear name.
2. A specific description.
3. Well-defined parameters.
4. A predictable output.
5. Useful error messages.

### 4.1 Tool Names

Tool names should describe the action being performed.

Good examples:

```text
search_documents
get_user_profile
create_calendar_event
send_email
get_order_status
```

Avoid vague names:

```text
process
handle_request
execute
do_task
```

A descriptive name helps the LLM understand when a tool should be used.

### 4.2 Tool Descriptions

Descriptions explain what a tool does and when it should be called.

Example:

```text
Tool: search_documents

Description:
Search the document collection for information
relevant to the supplied query.

Use this tool when the user asks questions
about uploaded or indexed documents.
```

A good description should clarify:

- What the tool does.
- When to use it.
- What information it expects.
- Any important limitations.

### 4.3 Parameters

Parameters define the information required by a tool.

Example:

```json
{
  "name": "search_documents",
  "parameters": {
    "query": {
      "type": "string",
      "description": "The search query"
    },
    "top_k": {
      "type": "integer",
      "description": "Maximum number of results",
      "default": 5
    }
  }
}
```

Parameters should be specific and validated.

Avoid accepting ambiguous inputs when a structured parameter would work better.

### 4.4 Error Messages

Tool errors should help the model decide what to do next.

Bad error:

```text
Error occurred.
```

Useful error:

```text
The requested document was not found.
Try searching with a broader query.
```

Another example:

```text
Invalid date format.
Expected format: YYYY-MM-DD.
```

The LLM can use informative errors to correct its arguments or choose another action.

### Tool Design Principles

- Keep tools focused on one responsibility.
- Use descriptive names and descriptions.
- Validate parameters before execution.
- Return structured and predictable outputs.
- Make errors actionable.
- Avoid exposing unnecessary functionality.

**Key idea:** Tools are the interface between the LLM and the outside world. Poor tool design leads to poor agent decisions.

---

## 5. Planning Patterns

Agents can use different strategies to decide what actions to take.

Three important patterns are:

1. ReAct.
2. Plan-then-execute.
3. Reflection and self-correction.

### 5.1 ReAct: Reason + Act

ReAct combines reasoning and action.

The agent repeatedly:

1. Thinks about what information or action is needed.
2. Performs an action.
3. Observes the result.
4. Uses the result to decide the next step.

```text
Think
  |
  v
Act
  |
  v
Observe
  |
  v
Think Again
  |
  v
Act Again
```

Example:

User asks:

"Find the latest version of a Python package and check whether it supports Python 3.12."

The agent might:

1. Decide to search for the package's latest release.
2. Call a package registry tool.
3. Observe the version.
4. Decide to inspect its compatibility information.
5. Call another tool.
6. Observe the result.
7. Generate an answer.

The agent does not need to decide every action beforehand.

**Best suited for:** Tasks where the next step depends on the result of the previous step.

### 5.2 Plan-Then-Execute

In this pattern, the agent creates a plan before executing the task.

Example:

User asks:

"Research three database technologies and compare their indexing capabilities."

The agent creates a plan:

```text
Plan:
1. Research PostgreSQL indexing.
2. Research MySQL indexing.
3. Research MongoDB indexing.
4. Compare supported index types.
5. Summarize the differences.
```

It then executes the steps.

Unlike ReAct, the agent starts with a more explicit plan.

**Advantages:**

- Provides a clear execution structure.
- Makes complex tasks easier to organize.
- Helps track progress.
- Can reduce unnecessary decisions during execution.

**Limitation:**

The original plan may need modification if unexpected results appear.

### 5.3 Reflection and Self-Correction

Reflection allows an agent to evaluate its own output or previous actions.

Example:

1. Agent generates a response.
2. Agent checks whether the response satisfies the task.
3. It identifies missing information or errors.
4. It revises the response.

```text
Generate Output
      |
      v
Evaluate Output
      |
      v
Is It Correct?
   /       \
 No         Yes
 |           |
 v           v
Revise     Finish
 |
 v
Evaluate Again
```

For example, an agent generating SQL might check:

- Are all requested columns included?
- Are the joins correct?
- Does the query follow the required constraints?
- Is there a syntax error?

It can then revise the query before returning it.

**Important:** Reflection does not guarantee correctness. An LLM can incorrectly evaluate its own output, so important results should still be checked using deterministic validation, tests, or external verification.

### Comparison

| Pattern | Main Idea | Useful When |
|---|---|---|
| ReAct | Think, act, observe repeatedly | Dynamic tasks |
| Plan-then-execute | Create a plan, then follow it | Multi-step tasks |
| Reflection | Evaluate and improve previous output | Quality checks and correction |

---

## 6. Memory

Agents often need to retain information across multiple steps.

Memory helps an agent avoid losing useful context.

There are three important categories:

### 6.1 Short-Term Memory

Short-term memory generally refers to the current conversation.

It contains:

- The user's latest request.
- Previous messages.
- Tool calls.
- Tool results.
- Information gathered during the current task.

Example:

```text
User: Find information about PostgreSQL indexes.

Assistant: Searching documentation.

Tool: Found 5 documents.

Assistant: The first document discusses B-tree indexes.
```

The agent uses this conversation history to decide what to do next.

### 6.2 Working State

Working state stores information required to complete the current task.

It is usually structured application data rather than simply the entire conversation history.

Example:

```json
{
  "task": "Compare database technologies",
  "completed_steps": [
    "PostgreSQL research",
    "MySQL research"
  ],
  "remaining_steps": [
    "MongoDB research",
    "Final comparison"
  ]
}
```

Working state helps the application track progress and avoid repeating completed work.

### 6.3 Long-Term Memory

Long-term memory stores useful information beyond the current interaction.

It may include:

- User preferences.
- Previous task outcomes.
- Important facts.
- Frequently used information.
- Information retrieved from previous sessions.

For example:

A research assistant might remember that a user prefers technical comparisons in tables.

Long-term memory can be implemented using:

- Databases.
- Key-value stores.
- Vector databases.
- Search indexes.

### What Should Be Stored?

Not every message needs to become memory.

Store information that is likely to be useful again.

Examples:

- Stable user preferences.
- Important project details.
- Repeated instructions.
- Relevant task history.

Avoid storing:

- Temporary information with no future value.
- Duplicate information.
- Large conversation histories without a clear purpose.
- Sensitive information without an appropriate reason and safeguards.

### Memory Comparison

| Type | Purpose | Example |
|---|---|---|
| Short-term | Current conversation context | Previous messages |
| Working state | Track current task progress | Completed steps |
| Long-term | Retain information across sessions | User preferences |

**Key idea:** Memory is not simply storing everything. It is deciding what information is worth retaining and retrieving when needed.

---

## 7. Context Management

Every LLM has a context window: the maximum amount of input and output tokens it can process in a single request.

As an agent performs more steps, its conversation history can grow.

For example:

```text
Step 1: User request
Step 2: Search tool call
Step 3: Search result
Step 4: Second tool call
Step 5: Second tool result
Step 6: Third tool call
Step 7: Third tool result
...
```

If the entire history is sent to the model on every iteration, context usage increases.

### Why Is This a Problem?

**1. Context window limits**

Eventually, the conversation may exceed the model's context window.

**2. Higher costs**

More input tokens generally mean higher API costs.

**3. Higher latency**

Larger prompts can take longer to process.

**4. Context degradation**

Important information can become harder for the model to use when surrounded by large amounts of irrelevant content.

### Common Context Management Strategies

#### A. Truncation

Remove older or less important messages.

Example:

```text
Before:
- User request
- Search result 1
- Search result 2
- Search result 3
- Tool output 1
- Tool output 2

After:
- User request
- Relevant search result
- Current task state
```

Truncation is simple but can remove information that later becomes important.

#### B. Summarization

Convert older conversation history into a shorter summary.

Example:

Instead of retaining several pages of tool output:

```text
The agent searched three documentation pages.
The relevant finding was that PostgreSQL supports
B-tree, Hash, GiST, SP-GiST, GIN and BRIN indexes.
```

The summary preserves important information while reducing token usage.

#### C. Selective Retrieval

Store information externally and retrieve only what is relevant to the current step.

For example:

- Keep task state in a database.
- Store research findings in a document store.
- Retrieve relevant findings when needed.

This avoids sending the entire history to the model.

### Cost Per Step

Suppose an agent makes multiple LLM calls.

Each call may include:

- System instructions.
- Conversation history.
- Tool descriptions.
- Previous tool results.
- The latest user request.

As history grows, the input token count can increase with every call.

A simplified cost model is:

`Total Cost = Σ (Input Tokens × Input Rate + Output Tokens × Output Rate)`

The exact pricing depends on the model and its provider.

**Key idea:** Context management is an important part of building reliable and cost-efficient agents.

---

## 8. Failure Modes

Agents introduce new failure possibilities because they repeatedly make decisions and execute actions.

A mistake in one step can affect every step that follows.

### 8.1 Infinite Loops

An agent may repeatedly call the same tool without making progress.

Example:

```text
Search -> No result
Search -> No result
Search -> No result
Search -> No result
...
```

**Prevention:**

- Set a maximum number of steps.
- Detect repeated tool calls.
- Add time limits.
- Stop when progress is not being made.

### 8.2 Wrong Tool Choice

The LLM may select a tool that does not match the task.

Example:

The user asks for an order's delivery status, but the agent calls a tool that creates a new order.

**Prevention:**

- Use clear tool names.
- Write specific descriptions.
- Avoid overlapping tool responsibilities.
- Validate whether the requested action matches the user's intent.

### 8.3 Bad Tool Arguments

The model may provide invalid or incomplete parameters.

Example:

```json
{
  "user_id": "abc",
  "amount": "many"
}
```

If the tool expects a numeric amount, this request is invalid.

**Prevention:**

- Validate arguments using schemas.
- Reject invalid inputs.
- Return actionable error messages.
- Allow controlled retries.

### 8.4 Context Drift

The agent may gradually lose track of the original user request.

For example:

The user asks for a comparison of three databases, but after several steps, the agent focuses only on PostgreSQL.

**Prevention:**

- Preserve the original task.
- Maintain structured working state.
- Summarize progress.
- Check that the final answer satisfies the original request.

### 8.5 Compounding Errors

An incorrect result from one step may become the input to the next step.

Example:

```text
Wrong Search Result
       |
       v
Incorrect Summary
       |
       v
Incorrect Analysis
       |
       v
Incorrect Final Answer
```

**Prevention:**

- Validate important tool outputs.
- Verify critical facts.
- Use deterministic checks where possible.
- Avoid treating every tool result as trustworthy.

### 8.6 Silent Early Stopping

An agent may stop before completing the user's task.

Example:

The user requests five research findings, but the agent returns only three without mentioning the missing results.

**Prevention:**

- Track task completion explicitly.
- Maintain a list of required outputs.
- Verify completion before generating the final answer.
- Clearly report incomplete work.

---

## 9. Guardrails

Guardrails are restrictions and safety mechanisms that prevent an agent from behaving unpredictably or performing unauthorized actions.

An agent should not be allowed to execute arbitrary actions without limits.

### 9.1 Maximum Steps

Set a limit on the number of iterations.

Example:

```python
MAX_STEPS = 10
```

If the agent reaches the limit, execution stops.

This prevents endless loops and uncontrolled tool usage.

### 9.2 Token and Cost Budgets

Set limits on:

- Total input tokens.
- Total output tokens.
- Number of model calls.
- Total API spending.

For example:

```text
Maximum steps: 10
Maximum model calls: 15
Maximum cost: $0.50
```

The values depend on the application.

### 9.3 Timeouts

Tools should not be allowed to run indefinitely.

Example:

```text
Search API timeout: 10 seconds
Database query timeout: 5 seconds
```

A timeout allows the application to recover from slow or unresponsive services.

### 9.4 Allowlists

Restrict the tools an agent can access.

For example:

A customer-support agent may be allowed to:

- Search orders.
- Read customer information.
- Check delivery status.

But it may not be allowed to:

- Delete customer accounts.
- Issue unrestricted refunds.
- Modify payment information.

The agent should only receive access to tools required for its task.

### 9.5 Human Approval

Some actions should require explicit human approval.

Examples:

- Sending an email.
- Issuing a refund.
- Deleting data.
- Making a payment.
- Modifying production infrastructure.

A possible execution flow:

```text
Agent Requests Action
        |
        v
Is Approval Required?
      /       \
    Yes        No
     |          |
     v          v
Human Review  Execute
     |
     v
Approved?
  /     \
Yes      No
 |        |
 v        v
Execute  Reject
```

### 9.6 Additional Validation

The application should validate:

- User permissions.
- Tool arguments.
- Resource ownership.
- Data formats.
- Business rules.

Never rely solely on the LLM to enforce security restrictions.

**Key idea:** The LLM decides what it wants to do, but the application controls what it is actually allowed to do.

---

## 10. Idempotency and Side Effects

This is particularly important when building agents that interact with real backend systems.

A tool call may fail even after the external operation has succeeded.

For example:

1. Agent requests a payment.
2. Payment service processes the payment.
3. Network connection fails before the response reaches the agent.
4. Agent assumes the operation failed.
5. Agent retries the payment.

Without protection, the user might be charged twice.

### What Is Idempotency?

An operation is idempotent if executing it multiple times produces the same final effect as executing it once.

For example:

```text
Set user status to ACTIVE
Set user status to ACTIVE
Set user status to ACTIVE
```

The final state remains `ACTIVE`.

Compare this with:

```text
Add ₹500 to account
Add ₹500 to account
Add ₹500 to account
```

Each execution changes the balance.

### Idempotency Keys

A common solution is to use an idempotency key.

Example:

```http
POST /payments
Idempotency-Key: payment-12345
```

The backend stores the result associated with the key.

If the same request is retried with the same key, the backend returns the previous result instead of processing the payment again.

### How This Applies to Agents

Agents frequently retry tool calls because of:

- Network failures.
- Timeouts.
- Invalid responses.
- Temporary service errors.
- Uncertain execution results.

The application must distinguish between:

- An operation that never happened.
- An operation that succeeded but whose response was lost.
- An operation that partially completed.

### Side Effects

A side effect is an operation that changes something outside the immediate computation.

Examples:

| Operation | Side Effect |
|---|---|
| Search documents | Usually none |
| Read user profile | Usually none |
| Send email | Email is sent |
| Create payment | Money is transferred |
| Delete record | Data is removed |
| Update database | Stored state changes |

Read-only operations are generally easier to retry safely.

Write operations need more careful handling.

### Practical Design Principles

- Use idempotency keys for retryable write operations.
- Validate requests before executing them.
- Store operation status.
- Make retries explicit and controlled.
- Avoid repeating irreversible actions.
- Require approval for high-impact operations.

**Key idea:** Agent reliability is not just about getting the correct LLM response. It also depends on how safely external operations are executed and retried.

---

## 11. Observability

Observability means being able to understand what happened inside a system by examining its logs, traces, and metrics.

For agents, this is especially important because execution can involve multiple LLM calls and tool interactions.

If an agent gives an incorrect answer, you should be able to determine where the failure occurred.

### What Should Be Logged?

For every agent step, capture relevant information:

| Field | Description |
|---|---|
| Run ID | Unique identifier for an agent execution |
| Step number | Current iteration |
| Model | Model used for the request |
| Input | Relevant model input |
| Output | Model response |
| Tool name | Tool selected by the agent |
| Tool arguments | Parameters passed to the tool |
| Tool result | Result returned by the tool |
| Latency | Time taken by the operation |
| Token usage | Input and output tokens |
| Cost | Estimated API cost |
| Error | Any failure during execution |

Sensitive information should be redacted or excluded from logs.

### Example Execution Trace

```text
Run ID: run_123

Step 1:
  Model: gpt-model
  Action: search_documents
  Input: "PostgreSQL indexing"
  Latency: 250ms
  Result: 5 documents found

Step 2:
  Model: gpt-model
  Action: read_document
  Input: document_42
  Latency: 180ms
  Result: Document retrieved

Step 3:
  Model: gpt-model
  Action: final_response
  Latency: 900ms
  Result: Answer generated

Total Steps: 3
Status: Completed
```

### Why Is Observability Important?

**1. Debugging**

Identify which model call or tool caused a failure.

**2. Performance**

Find slow tools and expensive model calls.

**3. Cost tracking**

Understand how much each agent execution costs.

**4. Reliability**

Identify repeated failures, unnecessary retries, and incomplete tasks.

**5. Reproducibility**

Use recorded inputs and outputs to investigate or replay an execution.

### Metrics Worth Tracking

- Task completion rate.
- Average steps per execution.
- Tool success rate.
- Tool failure rate.
- Average latency.
- Input and output tokens.
- Cost per task.
- Retry frequency.
- Human approval frequency.

### Replayability

If every step is recorded, you can reconstruct an execution:

```text
Original Request
      |
      v
Model Decision
      |
      v
Tool Call
      |
      v
Tool Result
      |
      v
Next Model Decision
```

This helps reproduce bugs and understand why the agent made a particular decision.

However, replaying a run does not guarantee identical results because model outputs and external tool responses may vary. Side-effecting tools must not be blindly executed again.

**Key idea:** If you cannot inspect what an agent did at each step, debugging and improving it becomes extremely difficult.

---

## 12. When Not to Build an Agent

Agents are useful, but they are not always the right solution.

Sometimes a simple function, API call, or predefined workflow is better.

### 12.1 Determinism

If the task requires the same input to produce predictable behavior, a deterministic implementation is usually preferable.

Example:

Calculating an invoice total should use normal application code rather than an LLM deciding how to calculate it.

### 12.2 Latency

Agents may require multiple LLM calls and tool executions.

For a task that needs a response within milliseconds, an agent may introduce unnecessary delay.

### 12.3 Cost

Every additional model call can increase API costs.

If a fixed pipeline can solve the task with one model call or no model call, an agent may be unnecessarily expensive.

### 12.4 Debuggability

A simple workflow is easier to inspect and test.

An agent may make different decisions across executions, making failures harder to reproduce.

### 12.5 Unnecessary Complexity

Do not introduce an agent when the next action is already known.

For example:

```text
User Input
    |
    v
Validate Input
    |
    v
Call API
    |
    v
Return Result
```

There is no meaningful reason to add an agent loop to this process.

### Decision Table

| Requirement | Better Choice |
|---|---|
| Fixed sequence of operations | Workflow |
| Predictable calculations | Normal application code |
| Simple API interaction | Direct API call |
| Dynamic tool selection | Agent |
| Multi-step research | Agent |
| Strict low-latency requirement | Deterministic workflow |
| High-risk financial operation | Controlled workflow with approval |

**Final principle:** Build an agent only when dynamic decision-making is necessary. More autonomy does not automatically mean a better system.

---

# Stage 5 Summary

| Concept | What to Remember |
|---|---|
| Agent | LLM that repeatedly chooses actions and observes results |
| Workflow vs Agent | Fixed execution vs dynamic decision-making |
| Agent Loop | Model → Tool → Result → Model |
| Tool Design | Clear names, descriptions, parameters and errors |
| ReAct | Think → Act → Observe |
| Plan-Then-Execute | Plan first, execute afterward |
| Reflection | Evaluate and correct previous output |
| Memory | Short-term, working state and long-term |
| Context Management | Truncation, summarization and selective retrieval |
| Failure Modes | Loops, bad tools, invalid arguments and compounding errors |
| Guardrails | Step limits, budgets, timeouts and approval |
| Idempotency | Safe handling of repeated operations |
| Observability | Logs, traces, metrics and execution replay |
| When Not to Build | Prefer simpler deterministic systems when possible |

## The Central Principle

An agent is not just an LLM connected to tools.

It is an application that manages decisions, execution, state, memory, failures, permissions, costs and external side effects.

The LLM provides the decision-making capability, but the surrounding application is responsible for making the system reliable and safe.
