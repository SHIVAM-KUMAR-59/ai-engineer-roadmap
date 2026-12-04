# AI Engineer Roadmap

Goal: become an **applied AI engineer** (building LLM and agent products: RAG, tool use, evals, reliability) with strong backend skills as the differentiator. FDE-style skills (customer-facing communication, scoping) get layered on at the end.

Starting point: zero AI knowledge. Each stage has a "done when" check, so skip ahead wherever you already pass it.

## [Stage 1: What AI actually is (~3 days)](/01_what_ai_actually_is/NOTES.md)

- Intuition for machine learning: models learn patterns from data, training vs inference, loss, gradient descent, what a neural network is.
- Keep math at intuition level (vectors, dot products, basic probability).
- Topics covered:
    - What machine learning is: learning from data vs hand-written rules
    - Training vs inference
    - Supervised vs unsupervised learning (just the idea)
    - Vectors and dot products (the only math you need up front)
    - Basic probability intuition
    - A model as a function with adjustable parameters
    - Loss function: how a model measures “how wrong”
    - Gradient descent: nudging parameters to reduce loss
    - Backpropagation (intuition only)
    - What a neuron and a neural network are
    - Activation functions (why they exist)
    - Overfitting vs underfitting, train/validation/test splits
    - Embeddings: turning things into vectors where similarity means closeness
- **Done when:** you can explain how a model "learns" and what an embedding is, without jargon.

## [Stage 2: How LLMs work (~2 weeks)](/02_how_llms_work/NOTES.md)

- Tokens, attention (intuition only), pretraining vs fine-tuning vs RLHF, context windows, temperature and sampling, why models hallucinate, what they can't do.
- Topics covered:
    - Tokens and tokenization (why models don’t see words)
    - Language modeling: predicting the next token
    - Why context matters: the problem attention solves
    - Attention (intuition only: each token deciding which other tokens to focus on)
    - The transformer at a high level (layers of attention plus feed-forward, no math)
    - Pretraining: what the model learns from internet-scale text
    - Fine-tuning and instruction tuning: turning a text predictor into an assistant
    - RLHF: learning from human preferences (intuition only)
    - Context window and why long contexts degrade
    - Sampling: temperature, top-p, why outputs vary
    - Hallucination: why it happens
What LLMs can’t do on their own: no live knowledge, no memory between chats, no actions without tools
- **Done when:** you can explain why the same prompt gives different answers, why long contexts degrade, and why a model can't "look something up" by itself.

## [Stage 3: Using LLMs well (~3 weeks)](/03_using_llms_well/NOTES.md)

- Prompting, system prompts, structured outputs (JSON schemas), tool calling, streaming, handling model errors.
- Topics covered:
    - The API call anatomy: messages, roles (system, user, assistant), max tokens, stop conditions
    - System prompts vs user prompts: what each is for
    - Prompting fundamentals: clear instructions, examples (few-shot), giving the model room to reason
    - Why prompts fail: ambiguity, conflicting instructions, missing context
    - Structured outputs: asking for JSON, schemas, and why the model can still break them
    - Validating outputs in code (Pydantic or Zod) and retrying on failure
    - Tool calling: how the model requests a function, how your app runs it and returns the result
    - Designing good tools: clear names, descriptions and parameters (the model only sees the description)
    - Errors and limits: rate limits, timeouts, retries with backoff, malformed output
    - Cost basics: tokens in vs out, why long prompts get expensive, prompt caching (idea only)
- **Build:** a small CLI tool that takes messy text and returns validated JSON, with retries on bad output.
- **Done when:** you can get reliable structured output and explain how tool calling works under the hood.

## [Stage 4: RAG (~4 weeks)](/04_rag/NOTES.md)

- Embeddings and vector search, chunking, hybrid search (keyword plus vector), reranking, retrieval metrics (recall@k).
- Topics covered:
    - Why RAG exists: what goes wrong when you paste everything into the prompt
    - Embedding models: turning text into vectors, and cosine similarity
    - Vector search: nearest neighbors, and the idea behind approximate indexes (HNSW, intuition only)
    - Chunking: fixed size, overlap, by sentence or heading, and the tradeoffs
    - Keyword search (BM25) and why it still beats vectors on exact terms like names and error codes
    - Hybrid search: combining keyword and vector results (reciprocal rank fusion)
    - Reranking: rescoring the top candidates with a stronger model
    - Prompting with retrieved context: citations, “answer only from the context,” handling “not found”
    - Metadata filtering: restricting search by source, date or type
    - Retrieval metrics: recall@k, precision@k, MRR
    - Failure analysis: telling bad retrieval from bad generation
- **Build:** a question-answering app over a real document set where you measure retrieval quality, not just eyeball answers.
- **Done when:** you can say why a wrong answer happened (bad retrieval vs bad generation) and fix it with data.

## [Stage 5: Agents (~5 weeks)](/05_agents/NOTES.md)

- The agent loop, planning, tool design, memory, multi-step failure modes, and when not to use an agent.
- **Build:** one agent that does a real task end to end, with logging of every step.
- **Done when:** you know why agents fail (looping, tool misuse, context drift) and have handled each in code.

## [Stage 6: Evals and observability (~3 weeks)](/06_evals_and_observability/NOTES.md)

- Golden datasets, LLM-as-judge and its biases, regression testing, tracing, cost and latency tracking.
- **Apply:** add an eval suite to your Stage 4 and Stage 5 projects.
- This stage separates strong candidates from demo builders.

## Stage 7: Production and flagship

- Caching, model routing, rate limits, prompt-injection defense, fallbacks, queues for long-running agent work.
- **Build:** one flagship system combining everything (the durable agent runtime is the strongest candidate), with benchmarks and a written post-mortem of what broke.

## Stage 8: Interview mode

- AI system design practice, mock interviews, DSA maintenance.
- FDE bridge: explain your project to non-engineers, practice scoping a vague problem out loud, do live demos.
