"""Selector: activation selection under a context budget.

Simple task -> one skill. Complex task -> an ordered composition.
Selection is semantic (embedding cosine), not keyword matching: the
founding MVP falsified keyword selection on real tasks (Chinese tasks
against English descriptions matched nothing).

Embeddings are pluggable. Configure an OpenAI-compatible endpoint via
SKILLSECO_EMBEDDING_BASE_URL / _API_KEY / _MODEL for real semantic
embeddings. Without one, a TF-IDF embedder runs as an explicitly
labelled degraded fallback — it is lexical, and the result says so.
"""
from __future__ import annotations

import json
import math
import os
import random
import re
import urllib.request
from collections import Counter

from .registry import ROLE_ORDER


class TfidfEmbedder:
    """Offline fallback: TF-IDF over word + CJK-bigram features.

    Degraded by design and labelled as such in every selection result.
    """
    name = "tfidf-fallback (lexical, degraded)"

    def __init__(self):
        self._idf = {}

    @staticmethod
    def _features(text: str) -> list:
        text = text.lower()
        words = re.findall(r"[a-z][a-z0-9_-]{2,}", text)
        han = re.findall(r"[\u4e00-\u9fff]", text)
        bigrams = ["".join(han[i:i + 2]) for i in range(len(han) - 1)]
        return words + bigrams

    def embed(self, texts: list) -> list:
        docs = [Counter(self._features(t)) for t in texts]
        df = Counter()
        for d in docs:
            df.update(d.keys())
        n = max(1, len(docs))
        self._idf = {t: math.log((n + 1) / (c + 1)) + 1.0 for t, c in df.items()}
        return [self._vec(d) for d in docs]

    def embed_query(self, text: str) -> dict:
        return self._vec(Counter(self._features(text)))

    def _vec(self, counts: Counter) -> dict:
        vec = {t: (1 + math.log(c)) * self._idf.get(t, 1.0) for t, c in counts.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {t: v / norm for t, v in vec.items()}

    @staticmethod
    def cosine(a: dict, b: dict) -> float:
        if len(a) > len(b):
            a, b = b, a
        return sum(v * b.get(t, 0.0) for t, v in a.items())


class OpenAICompatibleEmbedder:
    """Real semantic embeddings via any OpenAI-compatible /embeddings API."""
    name = "openai-compatible-embeddings"

    def __init__(self, base_url=None, api_key=None, model=None):
        self.base_url = (base_url or os.environ.get("SKILLSECO_EMBEDDING_BASE_URL", "")).rstrip("/")
        self.api_key = api_key or os.environ.get("SKILLSECO_EMBEDDING_API_KEY", "")
        self.model = model or os.environ.get("SKILLSECO_EMBEDDING_MODEL", "")
        if not (self.base_url and self.model):
            raise ValueError("embedding endpoint not configured")
        self._cache = {}

    def embed(self, texts: list) -> list:
        todo = [t for t in texts if t not in self._cache]
        if todo:
            req = urllib.request.Request(
                f"{self.base_url}/embeddings",
                data=json.dumps({"model": self.model, "input": todo}).encode(),
                headers={"Content-Type": "application/json",
                         **({"Authorization": f"Bearer {self.api_key}"} if self.api_key else {})},
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.load(resp)
            for text, item in zip(todo, sorted(data["data"], key=lambda d: d["index"])):
                self._cache[text] = item["embedding"]
        return [self._cache[t] for t in texts]

    def embed_query(self, text: str):
        return self.embed([text])[0]

    @staticmethod
    def cosine(a: list, b: list) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a)) or 1.0
        nb = math.sqrt(sum(y * y for y in b)) or 1.0
        return dot / (na * nb)


def default_embedder():
    try:
        return OpenAICompatibleEmbedder()
    except ValueError:
        return TfidfEmbedder()


def select(task: str, skills: list, embedder=None, ledger_stats: dict | None = None,
           budget_chars: int = 4000, exploration_rate: float = 0.1,
           seed: int | None = None, threshold: float = 0.08,
           task_type: str | None = None, host_model: str | None = None) -> dict:
    """Select a skill (simple) or composition (complex) for a task.

    Ledger credit adjusts scores within a bounded band (±0.05): fulfillment
    history breaks ties, it never overrides a clear relevance gap — that
    bound is the guard against the ledger reinforcing itself. Callers must
    pass contextual credit (Ledger.contextual_credit(task_type, host_model)),
    not global credit: unconditional credit was falsified 2026-12-18
    (seed credit squeezed into unrelated tasks).
    Exploration: with probability exploration_rate, one under-sampled skill
    (fewer than 3 recorded runs) joins the composition, marked as such —
    but only if it clears a relevance gate (score >= max(threshold,
    0.4 * top)). Ungated exploration injected unrelated skills into real
    tasks (2026-12-18 ljg test: noise in CI-fix and teaching tasks);
    diversity protection must not become negative transfer. Strong
    selection without exploration kills diversity; exploration without
    relevance kills trust.
    """
    if budget_chars < 0:
        raise ValueError("budget_chars must be non-negative")
    if not (0 <= exploration_rate <= 1):
        raise ValueError("exploration_rate must be between 0 and 1")
    embedder = embedder or default_embedder()
    active = [s for s in skills if s.status == "active"]
    if not active:
        return {"task": task, "task_type": task_type, "host_model": host_model,
                "complexity": "unknown", "composition": [],
                "embedder": embedder.name, "note": "no active skills in registry"}
    vecs = embedder.embed([f"{s.name} {s.trigger_description} {' '.join(s.triggers)}"
                           for s in active])
    q = embedder.embed_query(task)
    scored = []
    for s, v in zip(active, vecs):
        score = embedder.cosine(q, v)
        if ledger_stats and s.name in ledger_stats and ledger_stats[s.name]["runs"]:
            credit = ledger_stats[s.name]["credit"]
            score += max(-0.05, min(0.05, 0.05 * credit))
        scored.append((score, s))
    scored.sort(key=lambda x: -x[0])
    top = scored[0][0]
    if top < threshold:
        return {"task": task, "task_type": task_type, "host_model": host_model,
                "complexity": "unknown", "composition": [],
                "embedder": embedder.name,
                "note": "no skill cleared the relevance threshold; candidate for a new skill",
                "nearest": [{"skill": s.name, "score": round(sc, 3)} for sc, s in scored[:3]]}
    strong = [(sc, s) for sc, s in scored if sc >= max(threshold, 0.55 * top)]
    roles = {s.role for _, s in strong}
    # Complex = role-diverse strong matches, or a second skill nearly as
    # relevant as the first (complementary niches within one role).
    if len(strong) >= 2 and (len(roles) >= 2 or strong[1][0] >= 0.75 * top):
        chosen, complexity = strong[:4], "complex"
    else:
        chosen, complexity = scored[:1], "simple"
    # Context budget is a hard cap, exploration included: drop
    # lowest-scoring members until within budget; if even the best
    # single skill does not fit, activate nothing rather than overflow.
    while chosen and sum(s.activation_cost for _, s in chosen) > budget_chars:
        chosen.pop()
    if not chosen:
        return {"task": task, "task_type": task_type, "host_model": host_model,
                "complexity": "unknown", "composition": [],
                "embedder": embedder.name, "activation_chars": 0,
                "budget_chars": budget_chars,
                "note": "no relevant skill fits within the context budget",
                "nearest": [{"skill": s.name, "score": round(sc, 3)}
                            for sc, s in scored[:3]]}
    composition = [{"skill": s.name, "role": s.role, "score": round(sc, 3),
                    "exploration": False} for sc, s in chosen]
    # Exploration quota (diversity protection).
    rng = random.Random(seed)
    if exploration_rate > 0 and rng.random() < exploration_rate:
        chosen_names = {c["skill"] for c in composition}
        used = sum(c_cost for c_cost in
                   [next(s.activation_cost for s in active if s.name == c["skill"])
                    for c in composition])
        gate = max(threshold, 0.4 * top)
        score_by_name = {s.name: sc for sc, s in scored}
        under = [s for s in active if s.name not in chosen_names
                 and score_by_name[s.name] >= gate
                 and used + s.activation_cost <= budget_chars
                 and (not ledger_stats or ledger_stats.get(s.name, {}).get("runs", 0) < 3)]
        if under:
            pick = rng.choice(under)
            composition.append({"skill": pick.name, "role": pick.role,
                                "score": round(score_by_name[pick.name], 3),
                                "exploration": True})
    composition.sort(key=lambda c: ROLE_ORDER.get(c["role"], 2))
    return {"task": task, "task_type": task_type, "host_model": host_model,
            "complexity": complexity, "composition": composition,
            "embedder": embedder.name,
            "budget_chars": budget_chars,
            "activation_chars": sum(next(s.activation_cost for s in active
                                         if s.name == c["skill"]) for c in composition)}
