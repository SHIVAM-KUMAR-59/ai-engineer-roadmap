# How LLMs Work

These notes explain how Large Language Models (LLMs) process text, learn patterns, and generate responses. The goal is to understand what happens behind the scenes when we interact with tools like ChatGPT.

## Table of Contents

1. [Tokens and Tokenization](#1-tokens-and-tokenization)
2. [Language Modeling: Predicting the Next Token](#2-language-modeling-predicting-the-next-token)
3. [Why Context Matters](#3-why-context-matters)
4. [Attention](#4-attention)
5. [Pretraining](#6-pretraining)
6. [Fine-Tuning and Instruction Tuning](#7-fine-tuning-and-instruction-tuning)
7. [RLHF](#8-rlhf)
8. [Context Windows and Long-Context Limitations](#9-context-windows-and-long-context-limitations)
9. [Sampling: Temperature and Top-p](#10-sampling-temperature-and-top-p)
10. [Hallucinations](#11-hallucinations)
11. [What LLMs Cannot Do on Their Own](#12-what-llms-cannot-do-on-their-own)
12. [Summary](#summary)

---

## 1. Tokens and Tokenization

LLMs do not process text directly as humans see it. Before processing, text is divided into smaller units called **tokens**.

A token can represent a complete word, part of a word, punctuation, whitespace, or another text fragment.

### 1.1 What Are Tokens?

For example, a tokenizer might split:

`Machine learning is fascinating!`

Into:

`["Machine", " learning", " is", " fascinating", "!"]`

A word like `unbelievable` might be split into smaller pieces, depending on the tokenizer.

These examples are illustrative; actual tokenization depends on the model's tokenizer.

### 1.2 How Tokenization Works

1. **Tokenization:** Text is divided into tokens.
2. **Token IDs:** Each token is mapped to a numerical ID.
3. **Embeddings:** Token IDs are mapped to learned vector representations.
4. **Processing:** The neural network processes these representations to predict the next token.

The model therefore works with numerical representations rather than ordinary text.

### 1.3 Why Tokenization Matters

- **Context limits:** Models have context windows measured in tokens.
- **API costs:** Many APIs charge based on input and output token counts.
- **Language differences:** Some languages require more tokens than others to express similar content.
- **Text generation:** LLMs generate responses incrementally, predicting tokens one at a time.

---

## 2. Language Modeling: Predicting the Next Token

At its core, an LLM learns patterns from training data and uses them to predict the next token. This is called **next-token prediction**.

For example:

`The sun rises in the ___`

The model might predict `east` based on patterns it learned during training.

### 2.1 How It Works

Suppose the input is:

`Machine learning is`

The model might assign probabilities to possible next tokens:

| Token | Probability |
|---|---:|
| ` useful` | 0.40 |
| ` powerful` | 0.25 |
| ` a` | 0.20 |
| Other tokens | 0.15 |

*These probabilities are illustrative.*

The model selects a token, appends it to the input, and predicts the next token. This continues until a stopping condition is reached.

`Machine learning is` → `Machine learning is useful` → `Machine learning is useful for solving problems.`

### 2.2 Why It Matters

- **Incremental generation:** Responses are generated one token at a time.
- **Variable outputs:** Different tokens can be selected for the same input.
- **Hallucinations:** Fluent responses are not necessarily factually correct.
- **Context dependence:** Previous tokens influence the next prediction.

Although next-token prediction sounds simple, learning complex patterns enables LLMs to perform tasks such as coding, summarization, and question answering.

---

## 3. Why Context Matters

Consider these sentences:

- `The bank was beside the river.`
- `I deposited money at the bank.`

The word `bank` has different meanings depending on the surrounding words.

**Context helps an LLM interpret input and generate relevant responses.**

### 3.1 What Is Context?

Context refers to the information available to the model when generating a response. It can include:

- The current user message.
- Previous messages in a conversation.
- System instructions.
- Retrieved documents.
- Tool results included in the model's input.

For example:

`What is Python?`

This could refer to a programming language or a snake.

However:

`I'm learning backend development. What is Python?`

This context makes a programming-related answer more likely.

### 3.2 Parameters, Context, and Output

- **Parameters:** Learned numerical values that encode patterns acquired during training.
- **Context:** Information provided to the model for the current interaction.
- **Output:** Tokens generated using the learned parameters and available context.

Context is particularly important in Retrieval-Augmented Generation (RAG). A RAG system retrieves relevant documents and supplies their contents to the model to help answer questions.

### 3.3 Why Context Matters

- It helps resolve ambiguity.
- It allows the model to use conversation history and supplied information.
- Relevant context can improve responses but does not guarantee correctness.
- Attention helps the model identify relationships between tokens.

---

## 4. Attention

An embedding table maps each token ID to a learned vector. The same token ID initially maps to the same embedding, regardless of the context in which it appears.

However, a token's meaning depends on its surrounding text.

For example:

- `The bank is beside the river.`
- `I deposited money at the bank.`

The token `bank` starts with the same embedding in both sentences, but its contextual meaning differs.

**Attention allows the model to combine information from relevant tokens when building context-dependent representations.**

### 4.1 Self-Attention

**Self-attention** allows each token in a sequence to consider other tokens in that same sequence.

Consider:

`The animal didn't cross the street because it was tired.`

To interpret `it`, the model can use information from `animal` and other relevant tokens.

At a high level, self-attention works as follows:

1. Each token produces three vectors: **Query (Q), Key (K), and Value (V)**.
2. Queries and keys determine how much attention tokens should pay to one another.
3. These attention weights are used to combine the value vectors.
4. Each token receives a representation informed by other relevant tokens.

An intuitive analogy:

- **Query:** What information am I looking for?
- **Key:** What information do I contain?
- **Value:** What information can I contribute?

The model learns how to produce and use these vectors during training.

**Key takeaway:** Self-attention allows tokens to exchange information so their representations reflect the surrounding context.

### 4.2 Causal Self-Attention

In a standard decoder-only LLM, such as GPT-style models, self-attention uses a **causal mask** to prevent a token from attending to future tokens.

Consider:

`The cat sat on the mat`

When predicting the token after `The cat`, the model must not use `sat on the mat` because those tokens come later in the sequence.

Causal self-attention enforces this restriction:

- `The` can attend only to `The`.
- `cat` can attend to `The cat`.
- `sat` can attend to `The cat sat`.
- Later tokens can attend to earlier tokens and themselves.

This ensures that predictions are based only on the available preceding context.

**Why is it important?**

During next-token training and generation, the model must not see the future token it is supposed to predict. Causal masking prevents this information leakage.

*Note: Not every Transformer uses causal attention. Encoder models such as BERT typically use bidirectional self-attention.*

### 4.3 Multi-Head Attention

A sentence can contain multiple types of relationships between tokens.

For example:

`The developer fixed the bug because it was simple.`

Understanding this sentence may involve relationships between:

- `developer` and `fixed`
- `fixed` and `bug`
- `it` and `bug`
- `simple` and `bug`

A single attention mechanism may not capture every useful relationship equally well.

**Multi-head attention** uses multiple attention heads in parallel. Each head learns to focus on different patterns or relationships.

At a high level:

1. The input representations are projected into separate Query, Key, and Value vectors for each head.
2. Each head independently calculates attention and combines information.
3. The head outputs are combined into a single representation.

Different heads may learn different relationships, although their exact behavior is learned and is not guaranteed to follow a specific human-interpretable role.

**Key takeaway:** Multi-head attention lets the model examine different relationships within the same input in parallel.

### 4.4 Putting It Together

| Concept | Purpose |
|---|---|
| Self-attention | Allows tokens to use information from other tokens in the sequence. |
| Causal self-attention | Prevents tokens from attending to future tokens. |
| Multi-head attention | Uses multiple attention mechanisms in parallel to capture different relationships. |

As information passes through successive Transformer layers, token representations become increasingly contextualized.

---

## 5. The Transformer Architecture

The **Transformer** is the neural network architecture behind many modern LLMs.

A decoder-only Transformer, commonly used for text generation, contains repeated layers with components such as:

1. **Self-attention:** Combines information from relevant tokens.
2. **Feed-forward network:** Processes each token's representation to transform its features.
3. **Residual connections and normalization:** Help information and gradients flow through the network.

Token embeddings and positional information are also used so the model can process sequences.

At a high level:

`Input tokens → Embeddings → Transformer layers → Output probabilities → Next token`

Each layer transforms the representations, allowing the model to learn increasingly complex patterns.

**Key takeaway:** Attention helps tokens exchange information, while feed-forward networks further process the resulting representations.

---

## 6. Pretraining

**Pretraining** is the initial large-scale training process in which a model learns from a large collection of text and other data, depending on the model.

For a typical language model, training involves predicting tokens from their preceding context.

For example:

`Water freezes at ___`

The model learns patterns that help it predict a plausible continuation.

Through training, the model adjusts its parameters to reduce prediction errors across many examples.

Pretraining can help the model learn:

- Grammar and language patterns.
- Relationships between concepts.
- Information represented in its training data.
- Patterns in code and other supported data types.

Pretraining does not guarantee that every learned fact is accurate, current, or reliably retrievable.

**Key takeaway:** Pretraining develops the model's general capabilities by learning patterns from large-scale data.

---

## 7. Fine-Tuning and Instruction Tuning

A pretrained model learns to predict text, but that alone does not guarantee that it will follow instructions or behave like a helpful assistant.

**Fine-tuning** continues training a pretrained model on selected examples to adapt its behavior to a particular task or objective.

**Instruction tuning** is a type of fine-tuning that uses instruction-and-response examples to teach the model to respond to user requests.

For example:

**Instruction:** `Summarize this paragraph in three bullet points.`

**Desired behavior:** The model produces a concise summary in three bullet points.

Instruction tuning can improve how a model follows instructions, formats responses, and performs conversational tasks.

It does not automatically guarantee factual accuracy or eliminate hallucinations.

**Key takeaway:** Pretraining develops general capabilities, while instruction tuning helps shape how the model responds to requests.

---

## 8. RLHF

**Reinforcement Learning from Human Feedback (RLHF)** is a technique used to align a model's behavior with human preferences.

A simplified process is:

1. The model generates multiple responses to a prompt.
2. Human reviewers compare the responses and indicate which they prefer.
3. A reward model may be trained to predict those preferences.
4. Reinforcement learning can then optimize the language model toward responses with higher predicted rewards.

For example, reviewers might prefer an answer that is helpful, clear, and safe over one that is confusing or harmful.

RLHF is one approach to alignment; not every model uses it, and other preference-optimization methods also exist.

**Key takeaway:** RLHF uses human preferences to help shape model behavior, rather than relying only on next-token prediction during pretraining.

---

## 9. Context Windows and Long-Context Limitations

A **context window** is the maximum amount of tokenized information a model can process in a single interaction, subject to the model's specific limits.

It may include input messages, conversation history, retrieved documents, and other information supplied to the model. Depending on the system, generated tokens may also count toward the limit.

### Why Long Contexts Can Be Difficult

- **Limited capacity:** Inputs exceeding the context limit must be shortened, split, or otherwise managed.
- **Lost-in-the-middle effect:** Models can sometimes use information near the beginning or end of a long context more reliably than information buried in the middle.
- **Irrelevant information:** Extra content can distract from the information needed for the task.
- **Attention and computation costs:** Processing long sequences can require substantial computation.

A larger context window does not automatically mean the model will use every detail accurately.

**Key takeaway:** Context capacity determines how much information can be supplied, but relevance and the model's ability to use that information still matter.

---

## 10. Sampling: Temperature and Top-p

After processing the input, an LLM produces scores that can be converted into probabilities for possible next tokens.

**Sampling** determines how a token is selected from those probabilities.

### 10.1 Temperature

Temperature changes how concentrated or spread out the token probability distribution is.

- **Lower temperature:** Makes the model more likely to select high-probability tokens.
- **Higher temperature:** Makes lower-probability alternatives more likely to be selected.

For example, a lower temperature may produce more predictable wording, while a higher temperature may produce more varied wording.

Temperature does not add knowledge to the model or guarantee correctness.

### 10.2 Top-p Sampling

**Top-p sampling**, also called nucleus sampling, selects from a group of likely tokens whose combined probability reaches a chosen threshold.

For example, with `top_p = 0.9`, the model considers the smallest set of highest-probability tokens whose cumulative probability reaches at least 0.9, then samples from that set after renormalizing the probabilities.

- Lower `top_p` generally restricts the selection to fewer likely tokens.
- Higher `top_p` allows a broader range of tokens.

### 10.3 Why Outputs Vary

When sampling is enabled, the model may select different tokens on different runs, even for the same prompt.

Temperature and top-p affect token selection, not the model's underlying learned knowledge.

**Key takeaway:** Sampling controls how the model chooses among possible next tokens, influencing predictability and diversity.

---

## 11. Hallucinations

A **hallucination** occurs when an LLM generates information that is false, unsupported, or fabricated while presenting it as plausible.

For example, a model might invent a research paper, cite a nonexistent source, or confidently provide an incorrect technical explanation.

### Why Do Hallucinations Happen?

- **Prediction objective:** The model is trained to predict plausible continuations, which does not guarantee factual truth.
- **Missing information:** The necessary facts may not be available in its learned parameters or current context.
- **Ambiguous prompts:** The model may interpret a question incorrectly.
- **Weak evidence:** The model may generate a plausible answer despite insufficient supporting information.
- **Outdated knowledge:** Its learned information may not reflect recent events.

### How Can They Be Reduced?

- Provide relevant, trustworthy context.
- Use RAG to retrieve supporting documents.
- Use tools to check current or verifiable information.
- Evaluate outputs and verify important claims.
- Allow the model to express uncertainty when evidence is insufficient.

These methods can reduce hallucinations but cannot eliminate them entirely.

**Key takeaway:** A response can sound confident and still be wrong. Fluency is not proof of truth.

---

## 12. What LLMs Cannot Do on Their Own

An LLM has capabilities and limitations determined by its training, architecture, and the system in which it operates.

A model does not automatically have access to every external resource or the ability to perform real-world actions.

### 12.1 No Automatic Live Knowledge

A model's learned knowledge may become outdated after training.

It can answer questions about current events only when relevant information is available through its context or connected capabilities, such as web search.

### 12.2 No Guaranteed Memory Between Chats

A model does not automatically retain every previous conversation.

Persistent memory depends on the surrounding application and whether information is stored and supplied to the model in later interactions.

### 12.3 No Actions Without Tools

A language model can generate text describing an action, but that does not mean the action has actually happened.

For example, sending an email requires an application or tool capable of sending it.

With tool calling, an LLM-based system can:

1. Determine that a tool may be useful.
2. Generate a structured tool call.
3. Let the application execute the requested operation.
4. Use the returned result to generate a response.

The application must handle execution, permissions, errors, and other operational details.

**Key takeaway:** LLMs generate outputs. External systems provide capabilities such as live information, persistent storage, and real-world actions.

---

## Summary

The main concepts fit together as follows:

- **Tokenization** converts text into tokens and numerical IDs.
- **Embeddings** represent token IDs as vectors.
- **Attention** allows tokens to incorporate information from other tokens.
- **Transformers** process these representations through repeated neural network layers.
- **Pretraining** teaches general patterns from large-scale data.
- **Fine-tuning and alignment techniques** shape how models respond.
- **Context and sampling** influence the information available and how outputs are generated.
- **RAG and tools** extend an LLM-based system with retrieved information and external capabilities.
- **Evaluation and verification** help identify errors and improve reliability.

Understanding these fundamentals provides a foundation for building practical AI applications such as RAG pipelines, tool-using agents, and reliable LLM-powered systems.