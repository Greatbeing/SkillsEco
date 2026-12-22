"""Dense embedding score calibration helpers.

Dense embedding models commonly share a large common direction: raw cosines
between unrelated texts can sit around 0.4–0.6, so a sparse/TF-IDF relevance
floor (0.08) is meaningless. Subtracting the population mean vector before
cosine removes that shared baseline.
"""
from __future__ import annotations

import math
from operator import mul


def dot(a: list, b: list) -> float:
    """Dot product for dense vectors, using C-level sumprod when available."""
    if hasattr(math, "sumprod"):
        return math.sumprod(a, b)
    return sum(map(mul, a, b))


def center_vectors(vectors: list) -> tuple[list, list]:
    """Return (centered vectors, mean vector) using the population mean.

    `vectors` is a non-empty list of equal-length numeric vectors (or empty,
    in which case ([], []) is returned)."""
    vecs = [list(v) for v in vectors]
    if not vecs:
        return [], []
    dim = len(vecs[0])
    if any(len(v) != dim for v in vecs):
        raise ValueError("embedding dimension mismatch while centering")
    n = len(vecs)
    mean = [sum(column) / n for column in zip(*vecs)]
    return [[x - m for x, m in zip(v, mean)] for v in vecs], mean


def shift_vector(vector: list, mean: list) -> list:
    """Subtract a precomputed population mean from one vector."""
    if len(vector) != len(mean):
        raise ValueError(
            f"embedding dimension mismatch: {len(vector)} vs {len(mean)}")
    return [x - m for x, m in zip(vector, mean)]
