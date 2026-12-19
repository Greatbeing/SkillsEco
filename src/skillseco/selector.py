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

from .quarantine import quarantined
from .registry import ROLE_ORDER


class TfidfEmbedder:
    """Offline fallback: TF-IDF over word + CJK-bigram features.

    Degraded by design and labelled as such in every selection result.
    """
    name = "tfidf-fallback (lexical, degraded)"
    # Lexical scores run lower and noisier than semantic ones; as the
    # population grows, chance bigram overlap reaches ~0.097 for wholly
    # unrelated tasks (2026-12-18: quant task spuriously selected
    # gongwen-writing at 0.097 after 18 writing engines joined). The
    # degraded embedder therefore carries a higher relevance floor.
    relevance_floor = 0.10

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
           task_type: str | None = None, host_model: str | None = None,
           evidence_stats: dict | None = None) -> dict:
    """Select a skill (simple) or composition (complex) for a task.

    Ledger credit adjusts scores within a bounded band (±0.05): fulfillment
    history breaks ties, it never overrides a clear relevance gap — that
    bound is the guard against the ledger reinforcing itself. Relevance
    gates (threshold, strong set, exploration) judge the *raw* score:
    credit can neither create relevance for an unrelated skill nor destroy
    it for a relevant one (one regression record otherwise wiped 0.05 off
    gongwen-writing and nearly un-selected it for an actual 公文 task).
    The effective threshold is max(threshold, embedder.relevance_floor):
    the TF-IDF fallback's floor is higher because lexical noise grows with
    population size. Callers must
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
    Quarantine (RSI lane, 2026-12-19): self-generated skills without
    ledger evidence (evidence_stats = Ledger.report()["per_skill"])
    never enter the strong set or the primary slot — a generator that
    writes its own perfect contract and widest trigger description
    must not win selection on declarations. They may join only via
    the exploration quota, marked quarantine_trial, until they
    graduate on recorded outcomes. Without evidence_stats a
    self-generated skill stays quarantined: absence of evidence is
    the condition, not an excuse to skip the lane.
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
    # Quarantined skills are scored but never fitted: under the lexical
    # fallback, 60 wide-trigger generated skills entering the TF-IDF
    # corpus diluted idf until curated skills fell below threshold and
    # tasks selected nothing (flood test, 2026-12-19). Coordinate
    # inflation must not tax the eligible population's coordinates.
    held_names = {s.name for s in active if quarantined(s, evidence_stats)}
    eligible_skills = [s for s in active if s.name not in held_names]
    vecs = embedder.embed([f"{s.name} {s.trigger_description} {' '.join(s.triggers)}"
                           for s in eligible_skills])
    q = embedder.embed_query(task)
    vec_by_name = {s.name: v for s, v in zip(eligible_skills, vecs)}
    for s in active:
        if s.name in held_names:
            vec_by_name[s.name] = embedder.embed_query(
                f"{s.name} {s.trigger_description} {' '.join(s.triggers)}")
    eff_threshold = max(threshold, getattr(embedder, "relevance_floor", 0.0))
    scored = []  # (adjusted, raw, skill); gates use raw, ordering adjusted
    for s in active:
        v = vec_by_name[s.name]
        raw = embedder.cosine(q, v)
        score = raw
        if ledger_stats and s.name in ledger_stats and ledger_stats[s.name]["runs"]:
            credit = ledger_stats[s.name]["credit"]
            score += max(-0.05, min(0.05, 0.05 * credit))
        scored.append((score, raw, s))
    scored.sort(key=lambda x: -x[0])
    held = held_names
    eligible = [(sc, raw, s) for sc, raw, s in scored if s.name not in held]
    top_raw = max((raw for _, raw, _ in eligible), default=0.0)
    if top_raw < eff_threshold:
        return {"task": task, "task_type": task_type, "host_model": host_model,
                "complexity": "unknown", "composition": [],
                "embedder": embedder.name,
                "note": "no skill cleared the relevance threshold; candidate for a new skill",
                "nearest": [{"skill": s.name, "score": round(raw, 3)}
                            for _, raw, s in sorted(eligible, key=lambda x: -x[1])[:3]],
                "quarantine_candidates": [
                    {"skill": s.name, "score": round(raw, 3)}
                    for _, raw, s in sorted(scored, key=lambda x: -x[1])
                    if s.name in held and raw >= eff_threshold][:3]}
    # Secondary members clear a relative bar (half the top raw score) with a
    # lower absolute floor: a decompose-then-write task's second member
    # (zhangailing-writing, raw 0.066 behind cangjie 0.098) is genuinely
    # complementary yet below the primary threshold. The primary itself
    # already cleared eff_threshold, so population noise cannot enter here
    # without a relevant anchor.
    strong = [(sc, s) for sc, raw, s in eligible
              if raw >= max(0.5 * eff_threshold, 0.5 * top_raw)]
    # Substitute roles keep only their best member: style engines compete
    # for one voice, so cangjie + three writing engines is noise, while
    # cangjie (analyze) + one engine (write) is the real composition.
    deduped, seen_roles = [], set()
    for sc, s in strong:
        if s.role == "write":
            if "write" in seen_roles:
                continue
            seen_roles.add("write")
        deduped.append((sc, s))
    strong = deduped
    # Lineage subsumption (speciation, 2026-12-19): an offspring bred from
    # two parents already carries their inherited genes, so co-selecting a
    # parent beside its offspring pays activation twice for one capability
    # (first speciation test: verified-repair main-selected, yet
    # fix_verification still co-selected). When an offspring is in the
    # strong set, its parents leave it; parents keep their own niches for
    # tasks where the offspring does not clear the bar.
    subsumed = []
    offspring_parents = {par for _, s in strong for par in (getattr(s, "parents", None) or [])}
    if offspring_parents:
        kept = []
        for sc, s in strong:
            if s.name in offspring_parents and not getattr(s, "parents", None):
                subsumed.append(s.name)
            else:
                kept.append((sc, s))
        strong = kept
    roles = {s.role for _, s in strong}
    # Complex = role-diverse strong matches, or a second skill nearly as
    # relevant as the first (complementary niches within one role).
    if len(strong) >= 2 and (len(roles) >= 2 or strong[1][0] >= 0.75 * strong[0][0]):
        chosen, complexity = strong[:4], "complex"
    else:
        # Subsumed parents stay out of the simple fallback too, or the
        # parent re-enters as top-1 through the back door (first
        # speciation test, CI-fix task).
        relevant = [(sc, s) for sc, raw, s in eligible
                    if raw >= eff_threshold and s.name not in subsumed]
        chosen, complexity = relevant[:1], "simple"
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
                "nearest": [{"skill": s.name, "score": round(raw, 3)}
                            for _, raw, s in sorted(scored, key=lambda x: -x[1])[:3]]}
    composition = [{"skill": s.name, "role": s.role, "score": round(sc, 3),
                    "exploration": False, "quarantine_trial": False}
                   for sc, s in chosen]
    # Exploration quota (diversity protection).
    rng = random.Random(seed)
    if exploration_rate > 0 and rng.random() < exploration_rate:
        chosen_names = {c["skill"] for c in composition}
        used = sum(c_cost for c_cost in
                   [next(s.activation_cost for s in active if s.name == c["skill"])
                    for c in composition])
        gate = max(eff_threshold, 0.4 * top_raw)
        score_by_name = {s.name: raw for _, raw, s in scored}
        under = [s for s in active if s.name not in chosen_names
                 and score_by_name[s.name] >= gate
                 and used + s.activation_cost <= budget_chars
                 and (s.name in held
                      or not ledger_stats
                      or ledger_stats.get(s.name, {}).get("runs", 0) < 3)]
        if under:
            pick = rng.choice(under)
            composition.append({"skill": pick.name, "role": pick.role,
                                "score": round(score_by_name[pick.name], 3),
                                "exploration": True,
                                "quarantine_trial": pick.name in held})
    composition.sort(key=lambda c: ROLE_ORDER.get(c["role"], 2))
    return {"task": task, "task_type": task_type, "host_model": host_model,
            "complexity": complexity, "composition": composition,
            "subsumed_parents": subsumed,
            "quarantine_candidates": [
                {"skill": s.name, "score": round(raw, 3)}
                for _, raw, s in sorted(scored, key=lambda x: -x[1])
                if s.name in held and raw >= eff_threshold][:3],
            "embedder": embedder.name,
            "budget_chars": budget_chars,
            "activation_chars": sum(next(s.activation_cost for s in active
                                         if s.name == c["skill"]) for c in composition)}
