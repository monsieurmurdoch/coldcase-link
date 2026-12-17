"""Local evidence retrieval from source text, with exact spans and no generative output."""
import math
import re
from collections import Counter

from .research import fold

STOP = set("a an and as at by for from had have in is it of on or that the this to was were with".split())


def tokens(text):
    return [term for term in fold(text).split() if term not in STOP]


def retrieve(question, notes, limit=5):
    """BM25 over sentences. No remote service, implicit model downloads or prompts."""
    spans, freq = [], Counter()
    for note in notes:
        for span in re.finditer(r"[^.!?]+[.!?]*", note["text"]):
            counts = Counter(tokens(span[0]))
            if counts:
                spans.append((note["ref"], span.start(), span[0], counts))
                freq.update(counts.keys())
    if not spans:
        return []
    n = len(spans)
    avg = sum(sum(row[3].values()) for row in spans) / n
    terms = sorted(set(tokens(question)))
    scores = []
    for ref, pos, text, counts in spans:
        length = sum(counts.values())
        points = 0
        for word in terms:
            tf = counts[word]
            if tf:
                idf = math.log(1 + (n - freq[word] + .5) / (freq[word] + .5))
                points += idf * (tf * 2.2) / (tf + 1.2 * (.25 + .75 * length / avg))
        if points:
            scores.append(dict(ref=ref, offset=pos, passage=text, relevance=round(points, 4)))
    return sorted(scores, key=lambda item: -item["relevance"])[:limit]
