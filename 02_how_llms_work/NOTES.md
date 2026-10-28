# How LLMs Work

These notes explain the fundamentals of Large Language Models (LLMs), how they process input, and how they generate responses. The goal is to understand what's happening behind the scenes when we interact with tools like ChatGPT.

## Table of Contents
1. [Tokens and Tokenization](#1-tokens-and-tokenization)

---

## 1. Tokens and Tokenization

When we type a message into ChatGPT and press Enter, the text is not processed directly as ordinary words. Before the model can work with it, the text is converted into smaller units called **tokens**.

Tokens are the basic units of text that an LLM processes. Depending on the tokenizer, a token can represent a complete word, part of a word, punctuation, whitespace, or another text fragment.

### 1.1 What Are Tokens?

Consider the sentence:

`Machine learning is fascinating!`

A tokenizer might split it into pieces such as:

`["Machine", " learning", " is", " fascinating", "!"]`

This is only an illustrative example; the actual tokens depend on the tokenizer being used.

A less common or longer word, such as `unbelievable`, might be split into smaller pieces, for example:

`["un", "believ", "able"]`

However, tokenization is not always based on syllables, word length, or meaning. The exact split depends on the tokenizer's vocabulary and rules.

**How does the model use these tokens?**

1. **Tokenization:** The input text is divided into tokens.
2. **Token IDs:** Each token is mapped to a numerical ID from the tokenizer's vocabulary.
3. **Embeddings:** The model converts these IDs into vector representations called embeddings.
4. **Processing:** The model processes these representations through its neural network to predict what token should come next.

The model therefore operates on numerical representations of text rather than directly processing words as humans see them.

### 1.2 What Is Tokenization?

**Tokenization** is the process of splitting text into tokens and mapping those tokens to IDs that the model can process.

For example, the text:

`I love coding!`

might be split into:

`["I", " love", " coding", "!"]`

Each token is then mapped to a numerical ID.

Different models can use different tokenizers, so the same sentence may produce different tokens and token IDs depending on the model.

Tokenization matters because:

- **Context limits:** Models have a maximum context window measured in tokens, not simply words or characters.
- **Processing cost:** Many LLM APIs charge based partly on the number of input and output tokens.
- **Language differences:** Some languages and uncommon words may require more tokens than others to represent similar amounts of text.
- **Text generation:** LLMs generate responses by predicting tokens one at a time, rather than producing an entire paragraph in a single step.

Understanding tokenization is the first step toward understanding how LLMs process text and generate responses.

---