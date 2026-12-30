"""Rank upcoming events against a short interest profile using TF-IDF cosine similarity."""

import math
import re
from collections import Counter


def recommend(events, interests):
    def words(text):
        return Counter(re.findall(r"[a-z0-9]{2,}", text.casefold()))

    documents = [words(e["title"] + " " + e["details"]) for e in events]
    frequencies = Counter(term for doc in documents for term in doc)

    def unit_vector(counts):
        weights = {
            t: n * (1 + math.log((1 + len(documents)) / (1 + frequencies[t])))
            for t, n in counts.items()
        }
        length = math.sqrt(sum(v * v for v in weights.values())) or 1
        return {t: v / length for t, v in weights.items()}

    profile = unit_vector(words(interests))
    ranked = []
    for event, doc in zip(events, documents):
        score = sum(v * profile.get(k, 0) for k, v in unit_vector(doc).items())
        if score > 0:
            ranked.append((score, event))
    return [e for _, e in sorted(ranked, key=lambda item: -item[0])]
