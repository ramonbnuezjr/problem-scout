from __future__ import annotations

import math
import re
from collections import Counter


_TOKEN = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


def search(corpus: list[str], query: str, k: int = 5) -> list[dict]:
    """Small BM25 implementation for local dedupe until Mars RAG is available."""
    if not corpus:
        return []

    tokenized = [_tokens(text) for text in corpus]
    query_terms = _tokens(query)
    average_length = sum(len(tokens) for tokens in tokenized) / len(tokenized)
    document_frequency: Counter[str] = Counter()
    for tokens in tokenized:
        document_frequency.update(set(tokens))

    scores: list[tuple[float, int]] = []
    for index, tokens in enumerate(tokenized):
        frequencies = Counter(tokens)
        length = len(tokens)
        score = 0.0
        for term in set(query_terms):
            frequency = frequencies.get(term, 0)
            if not frequency:
                continue
            df = document_frequency.get(term, 0)
            idf = math.log(1 + (len(tokenized) - df + 0.5) / (df + 0.5))
            denominator = frequency + 1.2 * (1 - 0.75 + 0.75 * length / max(average_length, 1))
            score += idf * frequency * 2.2 / denominator
        scores.append((score, index))

    ranked = sorted(scores, reverse=True)
    return [{"text": corpus[index], "score": score} for score, index in ranked[:k] if score > 0]
