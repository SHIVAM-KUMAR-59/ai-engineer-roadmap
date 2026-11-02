# Retrieval-Augmented Generation (RAG)

These notes cover how retrieval-augmented generation (RAG) systems find relevant information and provide it to an LLM when answering a question. The goal is to understand the retrieval pipeline, the trade-offs behind its components, and how to evaluate and debug the final system.

## Table of Contents

1. [Why RAG Exists](#1-why-rag-exists)
2. [Embedding Models](#2-embedding-models)
3. [Vector Search](#3-vector-search)
4. [Chunking](#4-chunking)
5. [Keyword Search (BM25)](#5-keyword-search-bm25)
6. [Hybrid Search](#6-hybrid-search)
7. [Reranking](#7-reranking)
8. [Prompting with Retrieved Context](#8-prompting-with-retrieved-context)
9. [Metadata Filtering](#9-metadata-filtering)
10. [Retrieval Metrics](#10-retrieval-metrics)
11. [Failure Analysis](#11-failure-analysis)

---

## 1. Why RAG Exists

An LLM answers using the information available in its input and what it learned during training. Its training data may not include your private documents, current information, or the exact details needed for a question.

One simple approach is to paste all relevant documents into the prompt. This can work for small inputs, but it becomes less practical as the amount of information grows.

### 1.1 What Goes Wrong When You Paste Everything?

- **Context limits:** A model can only process a finite amount of input.
- **Cost and latency:** More input tokens can increase processing time and cost.
- **Irrelevant information:** Large prompts may contain lots of text unrelated to the question.
- **Lost-in-the-middle effects:** Models may not use every part of a long context equally well.
- **Maintenance:** Rebuilding a huge prompt whenever documents change is inconvenient.

A larger context window can help, but it does not automatically make every piece of context relevant or guarantee that the model will use it correctly.

### 1.2 What RAG Does

RAG separates finding information from generating an answer:

1. Prepare a collection of documents for search.
2. Receive a user's question.
3. Retrieve a small set of relevant passages.
4. Give those passages to the LLM with the question.
5. Generate an answer grounded in the retrieved context.

**Example:** Instead of pasting a 300-page employee handbook into every request, retrieve the few passages related to the user's question about leave policy.

**Key takeaway:** RAG does not make the model inherently more knowledgeable. It gives the application a way to find and supply relevant external information at query time.

---

## 2. Embedding Models

An embedding model converts text into a numerical vector. The vector is designed to represent useful features of the text so that similar pieces of text can often be found near one another in vector space.

### 2.1 From Text to Vectors

For example, an embedding model might place these sentences relatively close together:

- “How can I reset my password?”
- “I forgot my login credentials.”

Their wording differs, but their meanings are related.

The actual vectors may contain hundreds or thousands of numbers. They are not normally readable as human-interpretable features.

### 2.2 Semantic Similarity

A vector search system compares the embedding of a query with embeddings of stored text. A common comparison measure is cosine similarity.

For vectors `A` and `B`:

**Cosine Similarity:**

`cosine_similarity(A, B) = (A · B) / (||A|| × ||B||)`

- `A · B` is the dot product of the vectors.
- `||A||` is the magnitude (length) of vector `A`.
- `||B||` is the magnitude (length) of vector `B`.
- For nonzero vectors, cosine similarity is 1 when they point in the same direction, 0 when they are perpendicular, and -1 when they point in opposite directions.

Many embedding systems produce vectors where useful similarities are positive, but the interpretation and score distribution depend on the model.

### 2.3 Important Limitations

- Similarity is not proof that a passage answers the question.
- Exact identifiers, names, and codes may be missed by semantic search.
- Query and document embeddings should be compatible, usually from the same model or a model designed for the same retrieval setup.
- Changing the embedding model may require re-embedding the document collection.

**Key takeaway:** Embeddings make semantic matching possible, but the similarity score is a retrieval signal—not a correctness score.

---

## 3. Vector Search

Once documents have embeddings, vector search finds stored vectors that are close to the query vector.

### 3.1 Nearest Neighbors

Suppose a knowledge base contains 100,000 passages. At query time:

1. Convert the query into an embedding.
2. Compare it with stored passage embeddings.
3. Rank passages by the selected distance or similarity measure.
4. Return the top \(k\) candidates.

The value \(k\) controls how many candidates are returned. A small \(k\) is cheaper to process but may omit useful evidence. A larger \(k\) may improve coverage while introducing more irrelevant passages.

### 3.2 Exact Search vs Approximate Search

**Exact nearest-neighbor search** compares the query against every stored vector. It is conceptually simple, but can become expensive for large collections.

**Approximate nearest-neighbor (ANN) search** uses an index to find likely neighbors without exhaustively comparing every vector. It usually trades some retrieval accuracy for speed and scalability.

### 3.3 HNSW: Intuition

HNSW stands for *Hierarchical Navigable Small World*. It builds a graph of connections between vectors. Search moves through the graph toward promising nearby vectors, using multiple graph layers to help navigate the collection efficiently.

Think of it as navigating a map through connected landmarks instead of checking every address one by one.

- **Benefit:** Fast approximate search on large vector collections.
- **Trade-off:** Results may not always match exact nearest neighbors.
- **Tuning:** Index settings can affect search speed, memory use, and recall.

You do not need to implement HNSW from scratch to understand its role in a RAG pipeline.

**Key takeaway:** Vector search finds semantically similar candidates; an ANN index such as HNSW makes that search practical at larger scale.

---

## 4. Chunking

Documents are usually split into smaller pieces called *chunks* before embedding and indexing. Retrieval then returns passages rather than entire documents.

Chunking matters because the size and boundaries of a chunk affect what information is represented by its embedding and what context is available to the LLM.

### 4.1 Fixed-Size Chunking

Split text after a chosen number of tokens or characters.

- **Advantages:** Simple and predictable.
- **Disadvantages:** Can split a sentence, paragraph, code block, or idea in the middle.

### 4.2 Overlapping Chunks

Allow adjacent chunks to share some text.

- **Advantages:** Helps preserve information around chunk boundaries.
- **Disadvantages:** Creates duplicate content, increases storage, and can return redundant results.

### 4.3 Sentence-Based Chunking

Split text along sentence boundaries, sometimes combining several sentences into each chunk.

- **Advantages:** Avoids breaking sentences in the middle.
- **Disadvantages:** Individual sentences may lack enough context; sentence lengths vary.

### 4.4 Heading- or Structure-Based Chunking

Use headings, sections, paragraphs, or document structure to create chunks.

- **Advantages:** Can preserve the organization and meaning of manuals, documentation, and articles.
- **Disadvantages:** Sections can be extremely short or long, so extra rules may be needed.

### 4.5 Choosing Chunk Size

Very small chunks can lose context. Very large chunks can mix unrelated ideas and make retrieval less precise. The right choice depends on the source material, the questions users ask, and the model's context budget.

When useful, include the parent document title or heading as metadata or context so the retrieved passage is easier to interpret.

**Key takeaway:** There is no universally best chunking strategy. Compare approaches using representative questions and retrieval metrics rather than choosing a size by intuition alone.

---

## 5. Keyword Search (BM25)

Keyword search finds documents based on terms appearing in the query and the documents. BM25 is a widely used ranking method for this kind of lexical search.

Unlike vector search, keyword search does not need to infer that two differently worded sentences have similar meanings. It can be especially effective when the query contains exact terms.

### 5.1 Why Exact Terms Matter

Consider the query:

> What does error `E_CONN_RESET_1042` mean?

A vector search system may retrieve general network troubleshooting content even if it does not contain that exact error code. Keyword search can strongly favor a document that contains `E_CONN_RESET_1042`.

Keyword search is often useful for:
- Error codes and stack traces.
- Product names and people’s names.
- Ticket IDs and document identifiers.
- Exact technical terms and quoted phrases.

### 5.2 BM25 Intuition

BM25 scores documents using signals including:
- How often query terms appear in a document.
- How rare or informative those terms are across the collection.
- The document's length, with normalization to avoid favoring long documents unfairly.

Repeatedly mentioning a common word does not automatically make a document highly relevant. Rare, query-matching terms can contribute more to its score.

### 5.3 Limitations

- It may miss relevant documents that use synonyms or different wording.
- A matching keyword does not guarantee that the document answers the question.
- Tokenization and text processing affect which terms match.

**Key takeaway:** BM25 is strong at lexical matching, especially for exact terms. Vector search is strong at semantic similarity. Neither is best for every query.

---

## 6. Hybrid Search

Hybrid search combines lexical retrieval, such as BM25, with vector retrieval. The aim is to capture both exact-term matches and semantically related passages.

### 6.1 Basic Workflow

1. Run keyword search for the query.
2. Run vector search for the same query.
3. Combine the two ranked lists.
4. Return a final list of candidates for further processing.

A passage may appear in both lists. The system needs a way to merge the rankings.

### 6.2 Reciprocal Rank Fusion (RRF)

BM25 and vector search scores are on different scales, so directly adding their raw scores may be inappropriate. Reciprocal rank fusion combines results based on their positions in each ranked list.

A common form is:

**Reciprocal Rank Fusion (RRF):**

`RRF(d) = Σ [1 / (k + rank_r(d))]` for each ranked list `r` in `R`

- `d` is a document.
- `R` is the set of ranked result lists.
- `rank_r(d)` is the document's position in list `r`.
- `k` is a smoothing constant.

A document ranked highly in multiple lists tends to receive a strong combined score. A document absent from a list contributes nothing from that list.

### 6.3 Trade-Offs

- Hybrid search can improve coverage when lexical and semantic search find complementary results.
- It adds retrieval complexity and may increase latency.
- It does not guarantee improvement; performance depends on the corpus, queries, and ranking configuration.

**Key takeaway:** Hybrid search combines different retrieval signals. RRF is a practical way to merge ranked results without requiring their raw scores to be directly comparable.

---

## 7. Reranking

Initial retrieval is often optimized for speed. It returns a shortlist of candidates, which may include relevant passages alongside false positives.

A reranker evaluates the query and each candidate passage more carefully and assigns a new relevance score.

### 7.1 Retrieval Followed by Reranking

1. Retrieve, for example, 20–100 candidate passages using BM25, vector search, or hybrid search.
2. Score the query–passage pairs with a reranking model.
3. Sort candidates by the new scores.
4. Send the best few passages to the LLM.

The numbers above are illustrative, not universal settings.

### 7.2 Why Use a Separate Reranker?

A reranker can compare the query directly with each passage instead of relying only on precomputed embeddings or lexical ranking. This can improve the ordering of the initial candidates.

### 7.3 Trade-Offs

- **Quality:** May place the most relevant candidates higher.
- **Latency:** Each candidate must be scored, which adds work.
- **Cost:** Depends on the model and number of candidates.
- **Recall limit:** A reranker cannot recover a useful passage that the initial retrieval stage never returned.

**Key takeaway:** Retrieval finds a candidate set; reranking improves its order. A reranker cannot fix missing candidates, so both stages need evaluation.

---

## 8. Prompting with Retrieved Context

After retrieving passages, the application supplies them to the LLM along with the user's question and instructions for how to use the evidence.

### 8.1 A Grounded Prompt

A useful prompt should:
- Clearly separate the question from retrieved passages.
- Instruct the model to answer using the supplied context.
- Ask it not to invent unsupported facts.
- Specify what to do when the context does not contain the answer.
- Request citations or source identifiers when required.

For example:

```text
Answer the question using only the context provided below.
If the context does not contain enough information, say that you could not find the answer.
Cite the source ID for each factual claim.

Question:
{question}

Context:
{retrieved_passages}
```

This is a starting point, not a guarantee that the model will always follow the instructions.

### 8.2 Citations

Attach stable source information to each retrieved passage, such as:
- Document ID or title.
- Section or heading.
- Page number, when available.
- Chunk ID or source URL, when appropriate.

The application should preserve the connection between each passage and its original source. A citation is useful only if it points to evidence that actually supports the claim.

### 8.3 Handling “Not Found”

If retrieval returns no useful evidence, the application should not force the model to produce a confident answer. Depending on the application, it can:
- Say that the information was not found in the available sources.
- Ask the user to clarify the question.
- Suggest a different search.
- Escalate to a trusted source or human review.

A similarity threshold can help, but a single score threshold is not a universal way to decide whether evidence is sufficient.

**Key takeaway:** Retrieved context gives the model evidence to work with. Clear instructions, source tracking, and an explicit “not found” behavior help make answers more trustworthy.

---

## 9. Metadata Filtering

Metadata is information stored alongside a document or chunk. Examples include source, creation date, document type, author, product, or access permissions.

Metadata filtering restricts the set of candidates that retrieval can search or return.

### 9.1 Example

Suppose a knowledge base contains engineering documentation, support tickets, and product release notes. A user asks about a feature introduced in a recent release.

The application might filter for:
- `document_type = "release_note"`
- `date >= "2025-01-01"`
- `product = "product_x"`

The filter reduces the search space to documents matching those conditions before or during retrieval, depending on the search system.

### 9.2 Benefits

- Limits results to the relevant source or time period.
- Can reduce irrelevant matches.
- Supports multi-tenant or permission-aware retrieval when designed correctly.
- Lets applications express constraints that semantic similarity alone cannot represent.

### 9.3 Risks and Trade-Offs

- Incorrect metadata can hide relevant documents.
- Overly strict filters can leave too few candidates.
- Metadata must be normalized and maintained.
- Access-control filters must be enforced by the application or retrieval layer, not left to the LLM to decide.

**Key takeaway:** Metadata filtering adds explicit constraints to search. It can improve relevance, but incorrect filters can exclude the very evidence the user needs.

---

## 10. Retrieval Metrics

A RAG answer can only be grounded in the evidence the system retrieves. Retrieval metrics help measure whether relevant documents appear in the result list and how highly they rank.

To evaluate retrieval, create a small set of representative queries and label which documents or passages are relevant to each query. These labels form a ground-truth set for evaluation.

### 10.1 Recall@k

Recall@k measures how many of the known relevant items appear among the top \(k\) results.
**Recall@k:**

`Recall@k = (relevant items in the top k results) / (total known relevant items)`

For example, if there are 4 relevant passages and the top 5 results contain 3 of them:

`Recall@5 = 3 / 4 = 0.75`

This means the retrieval system found **75% of all relevant passages** within the top 5 results.

**Use it when:** Missing relevant evidence is a major concern.

### 10.2 Precision@k

Precision@k measures what fraction of the top \(k\) results are relevant.

**Precision@k:**

`Precision@k = (relevant items in the top k results) / k`

For example, if 3 of the top 5 results are relevant:

`Precision@5 = 3 / 5 = 0.60`

This means **60% of the retrieved results are relevant**.

**Use it when:** You want the returned shortlist to contain less irrelevant material.

### 10.3 Mean Reciprocal Rank (MRR)

Reciprocal rank measures the position of the first relevant result:

**Reciprocal Rank (RR):**

`RR = 1 / (rank of the first relevant result)`

For example, if the first relevant result appears at rank 3:

`RR = 1 / 3 ≈ 0.33`

MRR is the average reciprocal rank across a set of queries. If the first relevant result is ranked first, the reciprocal rank is 1. If it is ranked fourth, it is 0.25. If no relevant result appears within the evaluated list, its reciprocal rank is 0.

**Use it when:** Finding at least one useful result near the top is especially important.

### 10.4 Use Metrics Together

No single metric describes every aspect of retrieval quality:
- High recall with low precision may mean the system finds the evidence but returns too much irrelevant text.
- High precision with low recall may mean the top results are useful but important evidence is being missed.
- MRR focuses on the first relevant result, not the completeness of the entire list.

Measure metrics at a chosen \(k\), and compare systems on the same evaluation queries and relevance labels.

**Key takeaway:** Retrieval metrics turn “the search seems good” into measurable evidence. Use a representative query set and interpret metrics according to the application's needs.

---

## 11. Failure Analysis

When a RAG system gives a bad answer, changing the prompt immediately may not solve the problem. The failure could come from retrieval, generation, or the way the application connects the two.

### 11.1 Retrieval Failure

The system fails to find the evidence needed to answer the question.

Possible causes:
- The relevant document was never indexed.
- Chunking separated important information.
- The embedding model did not represent the query and passage usefully.
- BM25 missed a synonym or vector search missed an exact identifier.
- Filters excluded the relevant document.
- The right passage was retrieved but ranked too low and fell outside the top \(k\).

**How to investigate:** Inspect the retrieved passages and their ranks before looking at the generated answer.

### 11.2 Generation Failure

The system retrieved useful evidence, but the model did not use it correctly.

Possible causes:
- The model ignored or misread a relevant passage.
- The prompt did not clearly state the evidence requirements.
- The answer contains a claim unsupported by the context.
- The model misrepresented or incorrectly cited a source.
- The model failed to admit that the context was insufficient.

**How to investigate:** Check whether the retrieved context actually supports the expected answer, then compare it with the generated response.

### 11.3 Integration or Data Failure

Some failures sit outside the retrieval and generation stages:
- The source document is stale or incorrect.
- Text extraction lost tables, code, or important formatting.
- Metadata is wrong.
- The application passes different context from the passages shown in logs.
- A source ID or citation is mapped to the wrong document.

### 11.4 A Practical Debugging Sequence

1. Save the user query and the expected answer or relevant evidence.
2. Check whether the correct source exists in the indexed collection.
3. Inspect the initial retrieval results and their ranks.
4. Check whether filtering or chunking removed the needed information.
5. If using hybrid search, compare keyword and vector results separately.
6. Inspect reranking to see whether it demoted a useful passage.
7. Verify that the final prompt contains the right passages and source IDs.
8. Compare the generated answer with the retrieved evidence.
9. Record the failure and use it as a regression test.

**Key takeaway:** First determine whether the system retrieved the right evidence. If it did, investigate how the model used that evidence. This keeps debugging focused on the stage that actually failed.

---

## Summary

The key concepts in this stage are:

- **RAG:** Retrieves external information and supplies it to an LLM at query time.
- **Embeddings:** Represent text as vectors for semantic comparison.
- **Vector search:** Finds nearby vectors, often using approximate indexes for scale.
- **Chunking:** Determines the units of text available for retrieval.
- **BM25:** Ranks text using lexical signals and is useful for exact terms.
- **Hybrid search:** Combines lexical and semantic retrieval, often using RRF.
- **Reranking:** Reorders retrieved candidates using a stronger relevance model.
- **Grounded prompting:** Tells the LLM how to use evidence and what to do when it is missing.
- **Metadata filtering:** Applies explicit constraints to the searchable collection.
- **Retrieval metrics:** Measure whether relevant passages are found and ranked well.
- **Failure analysis:** Separates retrieval, generation, and data/integration problems.

The central principle is to evaluate the entire pipeline: whether the right evidence was available, whether retrieval found it, whether the prompt supplied it correctly, and whether the final answer was supported by that evidence.
