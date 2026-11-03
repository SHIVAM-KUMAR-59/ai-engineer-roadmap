from rank_bm25 import BM25Okapi
from .chunker import Chunk
import re

class BM25Retriever:
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks

        tokenized_corpus = []

        for chunk in self.chunks:
            tokens = self.tokenize(chunk.text)
            tokenized_corpus.append(tokens)

        self.bm25 = BM25Okapi(tokenized_corpus)


    def tokenize(self, text: str) -> list[str]:
        words = re.findall(r"\w+", text.lower())
        return words


    def retrieve(self, query: str, top_k: int = 5) -> list[Chunk]:
        tokenized_query = self.tokenize(query)
        scores = self.bm25.get_scores(tokenized_query)

        ranked_indices = sorted(
            range(len(scores)),
            key=lambda i: scores[i],
            reverse=True
        )

        top_k_indices = ranked_indices[:top_k]

        return [self.chunks[i] for i in top_k_indices]