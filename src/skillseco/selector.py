"""Selector: activation selection under a context budget.

Simple task -> one skill. Complex task -> an ordered composition.
Selection is semantic (embedding cosine), not keyword matching: the
founding MVP falsified keyword selection on real tasks (Chinese tasks
against English descriptions matched nothing).

Embeddings are pluggable. Configure an OpenAI-compatible endpoint via
SKILLSECO_EMBEDDING_BASE_URL / _API_KEY / _MODEL for real semantic
embeddings. Without one, a TF-IDF embedder runs as an explicitly
labelled degraded fallback — it is lexical, and the result says so.

Budget semantics: `activation_cost` is the full SKILL.md character count
loaded into context. `metadata_cost` (name + trigger contract) is what
the selector reads to score a skill; it is reported separately and is
not the activation budget.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import re
import struct
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

from . import crosslingual
from .dense import center_vectors, dot, shift_vector
from .ledger import TASK_TYPES
from .quarantine import quarantined
from .registry import ROLE_ORDER

DEFAULT_BUDGET_CHARS = 32000
_HEADING_RE = re.compile(r"^\s{0,3}#{1,4}\s+(.+?)\s*#*\s*$", re.M)
# Binary cache: fixed-width float64 records preserve exact JSON float values while
# avoiding a multi-second whole-file JSON parse on every CLI start.
_CACHE_MAGIC = b"SKILLSECO-EMB1\n"


class TfidfEmbedder:
    """Offline fallback: TF-IDF over word + CJK-bigram features.

    Degraded by design and labelled as such in every selection result.

    Cross-lingual repair (Experiment 004) is on by default: stopword
    removal, hyphen/underscore splitting, light stemming, and zh<->en
    concept expansion of the query (see crosslingual.py). In a mixed
    Chinese/English population the unrepaired features score a
    Chinese skill exactly 0 for an English task while English
    function words (`with`, `for`) carry maximum IDF and select any
    English skill. cross_lingual=False restores the old features
    exactly.
    """
    name = "tfidf-fallback (lexical, degraded)"
    # Lexical scores run lower and noisier than semantic ones; as the
    # population grows, chance bigram overlap reaches ~0.097 for wholly
    # unrelated tasks. The degraded embedder therefore carries a higher
    # relevance floor.
    relevance_floor = 0.10

    def __init__(self, cross_lingual: bool = True,
                 extended_concepts: bool = False):
        self.cross_lingual = cross_lingual
        self.extended_concepts = extended_concepts
        self._idf = {}

    @staticmethod
    def _features(text: str) -> list:
        text = text.lower()
        words = re.findall(r"[a-z][a-z0-9_-]{2,}", text)
        han = re.findall(r"[\u4e00-\u9fff]", text)
        bigrams = ["".join(han[i:i + 2]) for i in range(len(han) - 1)]
        return words + bigrams

    def embed(self, texts: list) -> list:
        fn = crosslingual.features if self.cross_lingual else self._features
        docs = [Counter(fn(t)) for t in texts]
        df = Counter()
        for d in docs:
            df.update(d.keys())
        n = max(1, len(docs))
        self._idf = {t: math.log((n + 1) / (c + 1)) + 1.0 for t, c in df.items()}
        return [self._vec(d) for d in docs]

    def embed_query(self, text: str) -> dict:
        if self.cross_lingual:
            return self._vec(crosslingual.expand_query(
                text, extended=self.extended_concepts))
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


class EmbeddingError(RuntimeError):
    """The embedding endpoint failed or returned an unusable response."""


class OpenAICompatibleEmbedder:
    """Real semantic embeddings via any OpenAI-compatible /embeddings API.

    Requests are batched, retried on transient failures, validated, and
    cached on disk by content hash (the cache never stores plaintext).
    Note: the endpoint receives skill trigger descriptions and task text.
    """
    name = "openai-compatible-embeddings"
    dense_vectors = True
    # Dense-model cosines share a high baseline (on 2026-12-19,
    # gemini-embedding-001 raw query/doc cosines on the 265-skill local
    # population ran 0.41-0.77, including unrelated tasks). `select` centers
    # vectors on the eligible population before cosine; 0.20 is the
    # calibrated floor for centered scores (see docs/ARCHITECTURE.md).
    center_embeddings = True
    relevance_floor = 0.20
    # Trigger-description pair similarities are also centered. On the
    # 2026-12-19 265-skill population, raw pair cosines were all >= 0.425
    # (median 0.566); centered scores matched TF-IDF edge density at
    # adjacent 0.40 (~231 pairs) and overlap 0.60 (~31 pairs).
    niche_adjacent = 0.40
    niche_overlap = 0.60
    substitute_min = 0.25
    # 32 inputs and 60 s per batch: Google's OpenAI-compatible endpoint took
    # ~45 s for 64-input batches on the free tier, while 32-input batches
    # completed in ~10-12 s; retries resend a whole batch, so smaller is safer.
    BATCH_SIZE = 32
    TIMEOUT = 60
    RETRIES = 2
    # A 429 from a free tier usually asks for tens of seconds; retrying after
    # the old 0.5-1 s only burned quota. Honour Retry-After / RetryInfo when
    # present, and give up instead of sleeping for an hour on a daily cap.
    RETRY_BASE = 0.5
    RETRY_MAX_WAIT = 65.0

    def __init__(self, base_url=None, api_key=None, model=None, cache_dir=None):
        self.base_url = (base_url or os.environ.get("SKILLSECO_EMBEDDING_BASE_URL", "")).strip().rstrip("/")
        self.api_key = (api_key or os.environ.get("SKILLSECO_EMBEDDING_API_KEY", "")).strip()
        self.model = (model or os.environ.get("SKILLSECO_EMBEDDING_MODEL", "")).strip()
        if not (self.base_url and self.model):
            raise ValueError("embedding endpoint not configured "
                             "(need SKILLSECO_EMBEDDING_BASE_URL and SKILLSECO_EMBEDDING_MODEL)")
        self.batch_size = self._env_number("SKILLSECO_EMBEDDING_BATCH_SIZE",
                                           self.BATCH_SIZE, int, 1)
        self.timeout = self._env_number("SKILLSECO_EMBEDDING_TIMEOUT",
                                        self.TIMEOUT, float, 0.001)
        self._cache = {}
        self._keys = []
        self._present = set()
        self._index = {}
        self._blob = b""
        self._dims = None
        if cache_dir is None:
            cache_dir = os.environ.get("SKILLSECO_CACHE_DIR") or Path.home() / ".skillseco" / "cache"
        digest = hashlib.sha256(f"{self.base_url}|{self.model}".encode("utf-8")).hexdigest()[:16]
        base = Path(cache_dir).expanduser()
        self.cache_path = base / f"embeddings-{digest}.bin"
        self.legacy_cache_path = base / f"embeddings-{digest}.json"
        self._load_cache_file()

    @staticmethod
    def _env_number(name: str, default, cast, minimum):
        raw = (os.environ.get(name) or "").strip()
        if not raw:
            return default
        try:
            value = cast(raw)
        except ValueError as exc:
            raise ValueError(f"{name} must be a number, got {raw!r}") from exc
        if value < minimum:
            raise ValueError(f"{name} must be >= {minimum}, got {value!r}")
        return value

    @staticmethod
    def _key(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def _remember(self, key: str, vec=None) -> None:
        if key not in self._present:
            self._present.add(key)
            self._keys.append(key)
        if vec is not None:
            self._cache[key] = vec

    def _has(self, key: str) -> bool:
        return key in self._present

    def _decode(self, key: str) -> list:
        if key in self._cache:
            return self._cache[key]
        offset = self._index.get(key)
        if offset is None or not self._dims:
            raise KeyError(key)
        vec = list(struct.unpack_from(f"<{self._dims}d", self._blob, offset))
        self._cache[key] = vec
        return vec

    def _load_binary_cache(self, raw: bytes) -> bool:
        if not raw.startswith(_CACHE_MAGIC):
            return False
        line_end = raw.find(b"\n", len(_CACHE_MAGIC))
        if line_end == -1:
            return False
        try:
            header = json.loads(raw[len(_CACHE_MAGIC):line_end].decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            return False
        if not (isinstance(header, dict)
                and header.get("base_url") == self.base_url
                and header.get("model") == self.model):
            return False
        dims, count = header.get("dims"), header.get("count")
        if (not isinstance(dims, int) or isinstance(dims, bool) or dims <= 0
                or not isinstance(count, int) or isinstance(count, bool) or count < 0):
            return False
        record = 64 + dims * 8
        start = line_end + 1
        if len(raw) != start + count * record:
            return False
        keys, index = [], {}
        for i in range(count):
            off = start + i * record
            try:
                key = raw[off:off + 64].decode("ascii")
            except UnicodeDecodeError:
                return False
            if len(key) != 64 or any(c not in "0123456789abcdef" for c in key):
                return False
            if key in index:
                return False
            keys.append(key)
            index[key] = off + 64
        self._blob = raw
        self._dims = dims
        self._keys = keys
        self._present = set(keys)
        self._index = index
        return True

    def _load_legacy_json(self) -> bool:
        try:
            data = json.loads(self.legacy_cache_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        if not (isinstance(data, dict) and data.get("base_url") == self.base_url
                and data.get("model") == self.model and isinstance(data.get("vectors"), dict)):
            return False
        loaded, dims = False, None
        for key, vec in data["vectors"].items():
            if isinstance(key, str) and isinstance(vec, list) and vec and all(
                    isinstance(x, (int, float)) and not isinstance(x, bool) for x in vec):
                values = [float(x) for x in vec]
                if dims is None:
                    dims = len(values)
                if len(values) != dims:
                    continue
                self._remember(key, values)
                loaded = True
        if loaded:
            self._dims = dims
            if self._save_cache_file():
                try:
                    self.legacy_cache_path.unlink()
                except OSError:
                    pass
        return loaded

    def _load_cache_file(self) -> None:
        try:
            raw = self.cache_path.read_bytes()
        except OSError:
            raw = None
        if raw is not None:
            try:
                if self._load_binary_cache(raw):
                    return
            except (OSError, ValueError):
                pass
        self._load_legacy_json()

    def _save_cache_file(self) -> bool:
        if not self._keys:
            return True
        dims = self._dims
        if not dims:
            return False
        header = json.dumps({
            "base_url": self.base_url, "model": self.model,
            "dims": dims, "count": len(self._keys),
        }, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
        record = dims * 8
        chunks = [_CACHE_MAGIC, header]
        for key in self._keys:
            chunks.append(key.encode("ascii"))
            if key in self._index:
                off = self._index[key]
                chunks.append(self._blob[off:off + record])
            else:
                vec = self._cache.get(key)
                if vec is None or len(vec) != dims:
                    return False
                chunks.append(struct.pack(f"<{dims}d", *vec))
        data = b"".join(chunks)
        tmp = self.cache_path.with_name(
            f"{self.cache_path.name}.{os.getpid()}.tmp")
        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            with open(tmp, "wb") as handle:
                handle.write(data)
                handle.flush()
            os.replace(tmp, self.cache_path)
            return True
        except OSError:
            try:
                tmp.unlink()
            except OSError:
                pass
            return False  # cache is best-effort; never fail an embedding call over it

    @staticmethod
    def _retry_delay(exc: urllib.error.HTTPError, body: str, attempt: int):
        """Seconds to wait before retrying, or None when the server asks for
        longer than RETRY_MAX_WAIT (a daily cap is not worth sleeping through)."""
        hints = []
        header = exc.headers.get("Retry-After") if exc.headers else None
        if header:
            try:
                hints.append(float(header))
            except ValueError:
                try:
                    when = parsedate_to_datetime(header)
                    if when.tzinfo is None:
                        when = when.replace(tzinfo=timezone.utc)
                    hints.append((when - datetime.now(timezone.utc)).total_seconds())
                except (TypeError, ValueError, OverflowError):
                    pass
        try:
            payload = json.loads(body)
        except ValueError:
            payload = None
        details = payload.get("error", {}).get("details") if isinstance(payload, dict) else None
        for detail in details if isinstance(details, list) else []:
            delay = detail.get("retryDelay") if isinstance(detail, dict) else None
            match = re.fullmatch(r"(\d+(?:\.\d+)?)s", delay.strip()) if isinstance(delay, str) else None
            if match:
                hints.append(float(match.group(1)))
        if hints:
            delay = max(0.0, max(hints))
            return delay if delay <= OpenAICompatibleEmbedder.RETRY_MAX_WAIT else None
        default = 5.0 if exc.code == 429 else OpenAICompatibleEmbedder.RETRY_BASE
        return min(OpenAICompatibleEmbedder.RETRY_MAX_WAIT, default * (2 ** attempt))

    def _request(self, texts: list) -> dict:
        body = json.dumps({"model": self.model, "input": texts}).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        last = None
        for attempt in range(self.RETRIES + 1):
            wait = None
            try:
                req = urllib.request.Request(f"{self.base_url}/embeddings",
                                             data=body, headers=headers)
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    return json.load(resp)
            except urllib.error.HTTPError as exc:
                raw = ""
                try:
                    raw = exc.read(4096).decode("utf-8", "replace")
                except OSError:
                    pass
                detail = " ".join(raw.split())[:1000]
                last = EmbeddingError(f"embedding request failed: HTTP {exc.code} {detail}".strip())
                if exc.code not in (408, 409, 425, 429, 500, 502, 503, 504):
                    raise last from exc
                wait = self._retry_delay(exc, raw, attempt)
                if wait is None:
                    raise last from exc
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last = EmbeddingError(f"embedding request failed: {exc}")
                wait = self.RETRY_BASE * (2 ** attempt)
            if attempt < self.RETRIES:
                time.sleep(wait)
        raise last

    def _fetch(self, batch: list) -> list:
        data = self._request(batch)
        items = data.get("data") if isinstance(data, dict) else None
        if not isinstance(items, list) or len(items) != len(batch):
            raise EmbeddingError("embedding response invalid: expected 'data' with one item per input")
        indexed = []
        for position, item in enumerate(items):
            if not isinstance(item, dict) or not isinstance(item.get("embedding"), list):
                raise EmbeddingError("embedding response invalid: item has no 'embedding' list")
            # OpenAI always sends `index`; Google's OpenAI-compatible endpoint
            # omits it for item 0 (proto3 default) and keeps 1, 2, ... An
            # omitted index therefore means "this item's position".
            index = item.get("index")
            if index is None:
                index = position
            if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < len(batch):
                raise EmbeddingError("embedding response invalid: missing or out-of-range 'index'")
            vec = item["embedding"]
            if not vec or not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in vec):
                raise EmbeddingError("embedding response invalid: vector must be non-empty numbers")
            indexed.append((index, [float(x) for x in vec]))
        indexed.sort(key=lambda pair: pair[0])
        if [i for i, _ in indexed] != list(range(len(batch))):
            raise EmbeddingError("embedding response invalid: duplicate or missing indices")
        vectors = [v for _, v in indexed]
        dims = {len(v) for v in vectors}
        if len(dims) != 1:
            raise EmbeddingError("embedding response invalid: inconsistent vector dimensions")
        if self._dims is not None and self._dims != next(iter(dims)):
            raise EmbeddingError("embedding dimension changed for this endpoint/model; "
                               "clear the embedding cache and retry")
        return vectors

    def embed(self, texts: list) -> list:
        texts = list(texts)
        if not texts:
            return []
        keys = [self._key(t) for t in texts]
        missing, seen = [], set()
        for t, k in zip(texts, keys):
            if not self._has(k) and k not in seen:
                seen.add(k)
                missing.append(t)
        for start in range(0, len(missing), self.batch_size):
            batch = missing[start:start + self.batch_size]
            vectors = self._fetch(batch)
            if self._dims is None:
                self._dims = len(vectors[0])
            for t, vec in zip(batch, vectors):
                self._remember(self._key(t), vec)
            # Persist after every batch: rate limits commonly interrupt a
            # 265-skill warm-up midway, and losing completed work would make
            # the next attempt pay for the same embeddings again.
            self._save_cache_file()
        return [self._decode(k) for k in keys]

    def embed_query(self, text: str):
        return self.embed([text])[0]

    @staticmethod
    def cosine(a: list, b: list) -> float:
        if len(a) != len(b):
            raise ValueError(f"embedding dimension mismatch: {len(a)} vs {len(b)}")
        na = math.sqrt(dot(a, a)) or 1.0
        nb = math.sqrt(dot(b, b)) or 1.0
        return dot(a, b) / (na * nb)


def default_embedder(prefer: str | None = None):
    if prefer == "tfidf":
        return TfidfEmbedder()
    try:
        return OpenAICompatibleEmbedder()
    except ValueError:
        return TfidfEmbedder()


def select(task: str, skills: list, embedder=None, ledger_stats: dict | None = None,
           budget_chars: int = DEFAULT_BUDGET_CHARS, exploration_rate: float = 0.1,
           seed: int | None = None, threshold: float = 0.08,
           task_type: str | None = None, host_model: str | None = None,
           evidence_stats: dict | None = None,
           use_fulfillment_memory: bool = True,
           body_aware: bool = True, body_weight: float = 0.7,
           cross_lingual: bool = True, extended_concepts: bool = True,
           coverage_weight: float = 0.1, rerank_top_k: int = 20,
           heading_weight: float = 0.0, heading_top_k: int = 250,
           heading_min_score: float = 0.3, heading_raw_query: bool = False,
           heading_raw_max_features: int = 6,
           strip_wrapper: bool = False, wrapper_strip_max_features: int = 2,
           heading_normalize: bool = False,
           body_floor_scale: float = 0.6,
           allow_oversize_single: bool = False,
           latin_min_coverage: float = 0.35,
           min_score: float | None = None) -> dict:
    """Select a skill (simple) or composition (complex) for a task.

    Ledger credit adjusts scores within a bounded band (±0.05): fulfillment
    history breaks ties, it never overrides a clear relevance gap. Relevance
    gates (threshold, strong set, exploration) judge the *raw* score: credit
    can neither create relevance for an unrelated skill nor destroy it for a
    relevant one. Pass contextual credit (Ledger.contextual_credit(task_type,
    host_model)) as ledger_stats; when it is None no credit is spent at all —
    unconditional global credit was falsified and is never a silent default.

    The effective threshold is max(threshold, embedder.relevance_floor):
    the TF-IDF fallback uses 0.10; a centered dense embedder uses 0.20.
    In body-aware mode the combined cosine runs on a lower scale, so the
    floor is multiplied by `body_floor_scale` (0.6 by default, calibrated
    on the 102 pre-existing calibration tasks; 0.7 restores the old
    scaling). `min_score` overrides the resulting floor directly.
    Embedders with `center_embeddings` subtract the candidate-population
    mean before cosine, and the result reports `score_calibration`.

    Query-coverage rerank (diagnostic 007): among the top `rerank_top_k`
    candidates by combined score, add `coverage_weight * coverage`, where
    coverage is the idf-weighted share of query features present in the
    skill's metadata or body text. The gate itself still judges the raw
    score, so lowering the floor never creates relevance. `coverage_weight=0`
    restores the pre-rerank order exactly. `body_weight=0.7` +
    `coverage_weight=0` + `body_floor_scale=0.7` reproduces the pre-007
    selector.

    Heading rerank (Experiment 008): among the top `heading_top_k`
    candidates by base score, add `heading_weight * max_cosine(query,
    markdown heading)` to both the gate and ordering score, using the
    body TF-IDF vectors (default weight 0.30). Markdown section headings
    are what a body-only task names; whole-body cosine dilutes them. Only
    the top-K candidates pay the extraction cost. Heading similarity below
    `heading_min_score` (default 0.3) is ignored: generic word overlap with
    an unrelated heading must not perturb natural-language tasks.
    `heading_weight=0` restores the pre-008 behavior exactly.

    `allow_oversize_single` only affects the final fallback: when no
    relevant skill fits the context budget, return the best relevant
    single skill marked `over_budget` instead of an empty composition.
    The hard cap is otherwise unchanged (default False).

    body_weight stays 0.7 (Experiment 003, preserved by the cross-lingual
    regression suite); diagnostic 007 raised coverage rerank and floor
    calibration, not the static body weight.

    Exploration: with probability exploration_rate, one under-sampled skill
    (fewer than 3 recorded non-seed runs) joins the composition, marked as
    such — but only if it clears a relevance gate (score >= max(threshold,
    0.4 * top)) and fits the remaining context budget. Ungated exploration
    injected unrelated skills into real tasks; diversity protection must not
    become negative transfer.

    Ablation (Experiment 001 arm B): use_fulfillment_memory=False ignores
    ledger_stats entirely — no credit adjustment and no ledger-derived
    under-sampling in exploration — while every other control stays on:
    relevance gates, budget, lineage subsumption, and quarantine via
    evidence_stats (a safety control, not fulfillment memory).

    Body-aware retrieval (Experiment 003): with the TF-IDF fallback,
    raw score = (1-body_weight)*metadata_cosine + body_weight*body_cosine
    over the full SKILL.md body. Held-out body-only hit@5 rose
    0.025 -> 0.575 with no metadata-task degradation (507-skill public
    dataset). Reranking metadata candidates was falsified as the
    architecture (gold rarely enters the candidate set). Dense
    embedders keep metadata-only scoring (embedding every body via API
    is a different cost class, unmeasured); the result labels which
    mode ran. body_aware=False restores metadata-only exactly.

    Cross-lingual repair (Experiment 004): on the TF-IDF path the
    query is expanded through a frozen zh<->en concept dictionary
    and features get stopword removal / name splitting / light
    stemming. Held-out cross-lingual hit@5 rose 0.148 -> 0.852 with
    same-language controls undegraded (524-skill mixed dataset;
    author-constructed tasks, so an upper bound). cross_lingual=False
    restores the pre-004 features exactly. Dense embedders are
    untouched: a multilingual embedding model is the real fix, this
    is the offline fallback's repair. `extended_concepts=True` (default,
    Experiment 009) adds generic task vocabulary from
    crosslingual.CONCEPTS_EXTRA; False restores the frozen 004 map.

    Heading rerank (Experiment 009) uses a 120-candidate pool by default so
    low-base-score skills with an exact section heading still enter; the
    candidate pool size is reported as `heading_top_k`.

    Default budget (Experiment 010): raised from 32,000 to 40,000 chars so a
    relevant 32,987-char skill is not silently replaced by lower-scoring
    affordable ones. The budget remains a hard cap.

    Heading rerank details (Experiment 011): a prompt wrapper such as
    "Help me with the following:" is stripped before scoring for short
    keyword-style queries; heading numbering ("Step 2:", "3.") is normalized;
    and short queries (<= heading_raw_max_features) also score headings with
    the unexpanded query so concept bigrams do not dilute exact section
    matches. Long natural-language tasks keep the expanded query.

    Quarantine (RSI lane): self-generated skills without ledger evidence
    (evidence_stats = Ledger.report()["per_skill"]) never enter the strong
    set or the primary slot. They may join only via the exploration quota,
    marked quarantine_trial, until they graduate on recorded non-seed
    outcomes. If no eligible skill clears the threshold, a quarantine trial
    may still be surfaced through the exploration quota so a population of
    self-generated skills is not deadlocked.
    """
    if budget_chars < 0:
        raise ValueError("budget_chars must be non-negative")
    if not (0 <= exploration_rate <= 1):
        raise ValueError("exploration_rate must be between 0 and 1")
    if task_type is not None and task_type not in TASK_TYPES:
        raise ValueError(f"task_type must be one of {TASK_TYPES}, got {task_type!r}")
    if not use_fulfillment_memory:
        ledger_stats = None
    embedder = embedder or default_embedder()
    if isinstance(embedder, TfidfEmbedder):
        embedder = TfidfEmbedder(cross_lingual=cross_lingual,
                                 extended_concepts=extended_concepts)
    active = [s for s in skills if s.status == "active"]
    match_task = task
    if strip_wrapper:
        stripped = crosslingual.strip_prompt_wrapper(task)
        if (stripped != task
                and len(crosslingual.content_features(stripped))
                <= wrapper_strip_max_features):
            match_task = stripped
    rng = random.Random(seed)
    base = {"task": task, "task_type": task_type, "host_model": host_model,
            "embedder": embedder.name,
            "score_calibration": ("centered-cosine" if getattr(
                embedder, "center_embeddings", False) else "raw-cosine"),
            "budget_chars": budget_chars,
            "credit_mode": "contextual" if ledger_stats else "none",
            "fulfillment_memory": bool(use_fulfillment_memory),
            "body_aware": False,
            "coverage_weight": float(coverage_weight),
            "heading_weight": float(heading_weight),
            "heading_top_k": int(heading_top_k),
            "heading_min_score": float(heading_min_score),
            "heading_raw_query": bool(heading_raw_query),
            "heading_raw_max_features": int(heading_raw_max_features),
            "strip_wrapper": bool(strip_wrapper),
            "wrapper_strip_max_features": int(wrapper_strip_max_features),
            "heading_normalize": bool(heading_normalize),
            "extended_concepts": bool(extended_concepts),
            "allow_oversize_single": bool(allow_oversize_single),
            "min_score": min_score,
            "latin_min_coverage": float(latin_min_coverage),
            "cross_lingual": bool(cross_lingual
                                  and isinstance(embedder, TfidfEmbedder))}
    if not active:
        return {**base, "complexity": "unknown", "composition": [],
                "activation_chars": 0, "metadata_chars": 0,
                "subsumed_parents": [], "quarantine_candidates": [],
                "note": "no active skills in registry"}

    def meta_cost(s) -> int:
        return getattr(s, "metadata_cost",
                       len(getattr(s, "trigger_description", "")) + len(s.name))

    def act_cost(s) -> int:
        return getattr(s, "activation_cost", meta_cost(s))

    by_name = {s.name: s for s in active}
    # Quarantined skills are scored but never fitted: under the lexical
    # fallback, wide-trigger generated skills entering the TF-IDF corpus
    # dilute idf until curated skills fall below threshold. Coordinate
    # inflation must not tax the eligible population's coordinates.
    held_names = {s.name for s in active if quarantined(s, evidence_stats)}
    eligible_skills = [s for s in active if s.name not in held_names]
    meta_doc_by_name = {s.name: f"{s.name} {s.trigger_description} "
                                 f"{' '.join(s.triggers)}"
                        for s in eligible_skills}
    vecs = embedder.embed([meta_doc_by_name[s.name]
                           for s in eligible_skills]) if eligible_skills else []
    raw_by_name = {s.name: v for s, v in zip(eligible_skills, vecs)}
    q = embedder.embed_query(match_task)
    for s in active:
        if s.name in held_names:
            raw_by_name[s.name] = embedder.embed_query(
                f"{s.name} {s.trigger_description} {' '.join(s.triggers)}")
    if getattr(embedder, "center_embeddings", False) and raw_by_name:
        # Center on the eligible population (never let quarantined skills
        # shift the reference), then apply the same mean to every vector.
        basis = ([raw_by_name[s.name] for s in eligible_skills]
                 or list(raw_by_name.values()))
        _, mean = center_vectors(basis)
        q = shift_vector(q, mean)
        vec_by_name = {name: shift_vector(v, mean)
                       for name, v in raw_by_name.items()}
    else:
        vec_by_name = raw_by_name

    # Body-aware combined scoring (Experiment 003), TF-IDF path only.
    body_scores = {}
    if (body_aware and isinstance(embedder, TfidfEmbedder)
            and eligible_skills
            and sum(bool(getattr(s, "body", "")) for s in eligible_skills)
            >= max(1, len(eligible_skills) // 2)):
        body_emb = TfidfEmbedder(cross_lingual=cross_lingual,
                                 extended_concepts=extended_concepts)
        bvecs = body_emb.embed([getattr(s, "body", "") or ""
                                for s in eligible_skills])
        bq = body_emb.embed_query(match_task)
        body_scores = {s.name: body_emb.cosine(bq, v)
                       for s, v in zip(eligible_skills, bvecs)}
        for s in active:
            if s.name in held_names:
                body_scores[s.name] = body_emb.cosine(
                    bq, body_emb.embed_query(getattr(s, "body", "") or ""))
        base["body_aware"] = True
        base["body_weight"] = body_weight

    eff_threshold = max(threshold, getattr(embedder, "relevance_floor", 0.0))
    if body_scores:
        # Combined scores run lower than metadata-only cosines; use the
        # calibrated body floor scale (0.6 -> 0.06 at the default floor).
        eff_threshold = eff_threshold * body_floor_scale
    if min_score is not None:
        eff_threshold = min_score
    scored = []  # (adjusted, raw, skill); gates use raw, ordering adjusted
    for s in active:
        raw = embedder.cosine(q, vec_by_name[s.name])
        if body_scores:
            raw = ((1 - body_weight) * raw
                   + body_weight * body_scores.get(s.name, 0.0))
        score = raw
        if ledger_stats and s.name in ledger_stats:
            st = ledger_stats[s.name] or {}
            if st.get("runs", st.get("real_runs", 0)):
                credit = st.get("credit", 0.0)
                score += max(-0.05, min(0.05, 0.05 * credit))
        scored.append((score, raw, s))
    if body_scores and heading_weight > 0:
        # Heading rerank: index markdown section titles separately; only the
        # top-K base candidates pay the extraction cost. The heading cosine
        # joins both the gate and ordering score (it is a lexical field at
        # the same scale as the body cosine).
        h_feat_fn = (crosslingual.features if body_emb.cross_lingual
                     else TfidfEmbedder._features)
        # Also score against the unexpanded query: cross-lingual expansion
        # adds many concept bigrams that dilute an exact heading match. Only
        # short keyword-style queries benefit; long natural-language tasks
        # keep the expanded query (Experiment 010 ablation).
        raw_feats = h_feat_fn(match_task)
        bq_raw = (body_emb._vec(Counter(raw_feats))
                  if (heading_raw_query
                      and 0 < len(raw_feats) <= heading_raw_max_features)
                  else bq)
        top_for_heading = sorted(
            scored, key=lambda x: (-x[1], x[2].name))[:max(1, heading_top_k)]
        for adj, raw, s in top_for_heading:
            body = getattr(s, "body", "") or ""
            headings = []
            for m in _HEADING_RE.finditer(body):
                h = re.sub(r"[`*_#>\[\]()]", "", m.group(1)).strip()
                if heading_normalize:
                    h = re.sub(r"^\s*(?:step\s*)?\d+\s*[\).\:\-]\s*", "",
                               h, flags=re.I).strip()
                if h:
                    headings.append(h)
            h_score = 0.0
            for h in headings:
                h_vec = body_emb._vec(Counter(h_feat_fn(h)))
                h_score = max(h_score, body_emb.cosine(bq, h_vec),
                              body_emb.cosine(bq_raw, h_vec))
            if h_score >= heading_min_score and h_score > 0:
                bonus = heading_weight * h_score
                idx = next(i for i, row in enumerate(scored)
                           if row[2].name == s.name)
                scored[idx] = (adj + bonus, raw + bonus, s)
    if body_scores and coverage_weight > 0:
        # Query-coverage rerank: only the top-K candidates pay the feature
        # extraction cost; gates still read the raw score.
        scored.sort(key=lambda x: (-x[0], x[2].name))
        feat_fn = (crosslingual.features
                   if getattr(embedder, "cross_lingual", False)
                   else TfidfEmbedder._features)
        q_total = sum(q.values()) or 1.0
        k = rerank_top_k if rerank_top_k and rerank_top_k > 0 else len(scored)
        for i in range(min(k, len(scored))):
            adj, raw, s = scored[i]
            doc_feats = set(feat_fn(meta_doc_by_name.get(
                s.name, f"{s.name} {s.trigger_description}")))
            if getattr(s, "body", ""):
                doc_feats |= set(feat_fn(s.body))
            cov = sum(w for t, w in q.items() if t in doc_feats) / q_total
            scored[i] = (adj + coverage_weight * cov, raw, s)
    scored.sort(key=lambda x: (-x[0], x[2].name))

    def sorted_by_raw(rows):
        return sorted(rows, key=lambda x: (-x[1], -x[0], x[2].name))

    eligible = [(adj, raw, s) for adj, raw, s in scored if s.name not in held_names]
    hold_candidates = [
        {"skill": s.name, "score": round(raw, 3)}
        for _, raw, s in sorted_by_raw(
            [(adj, raw, s) for adj, raw, s in scored if s.name in held_names])
        if raw >= eff_threshold][:3]
    top_raw = max((raw for _, raw, _ in eligible), default=0.0)
    nearest = [{"skill": s.name, "score": round(raw, 3)}
               for _, raw, s in sorted_by_raw(eligible)[:3]]

    def result(composition, complexity, **extra):
        out = {**base, "complexity": complexity if composition else "unknown",
               "composition": composition,
               "activation_chars": sum(act_cost(by_name[c["skill"]]) for c in composition),
               "metadata_chars": sum(meta_cost(by_name[c["skill"]]) for c in composition),
               "subsumed_parents": extra.pop("subsumed_parents", []),
               "quarantine_candidates": hold_candidates}
        out.update(extra)
        return out

    if top_raw < eff_threshold:
        if exploration_rate > 0 and rng.random() < exploration_rate:
            trials = [(adj, raw, s) for adj, raw, s in scored
                      if s.name in held_names and raw >= eff_threshold
                      and act_cost(s) <= budget_chars]
            if trials:
                trials.sort(key=lambda x: (-x[1], x[2].name))
                _, raw, pick = rng.choice(trials)
                comp = [{"skill": pick.name, "role": pick.role,
                         "score": round(raw, 3), "exploration": True,
                         "quarantine_trial": True}]
                return result(comp, "simple",
                              note="no eligible skill cleared the relevance threshold; "
                                   "quarantine trial via exploration quota")
        return result([], "unknown",
                      note="no skill cleared the relevance threshold; candidate for a new skill",
                      nearest=nearest)


    # Latin coverage gate (Experiment 014): English off-topic queries
    # clear the relevance floor on generic vocabulary overlap ("book",
    # "music", "package") while Chinese equivalents are refused 10/10.
    # Score cannot separate them (false picks 0.097-0.195 overlap true
    # tasks); query-feature coverage of the top pick can (false <=0.25,
    # English true tasks >=0.22, mostly >0.35). Chinese tasks are exempt:
    # cross-lingual feature coverage is structurally low for true tasks.
    # Gate needs a real population for idf to mean anything; below 20
    # eligible skills coverage statistics are degenerate (unit fixtures).
    if (latin_min_coverage > 0 and top_raw >= eff_threshold
            and len(eligible_skills) >= 20):
        latin = sum(c.isascii() and c.isalpha() for c in match_task)
        cjk = sum('\u4e00' <= c <= '\u9fff' for c in match_task)
        if latin >= 10 and latin > 3 * cjk:
            top_skill = max(eligible, key=lambda x: x[0])[2]
            feat_fn = (crosslingual.features
                       if getattr(embedder, "cross_lingual", False)
                       else TfidfEmbedder._features)
            q_feats = set(feat_fn(match_task))
            # idf-weighted coverage: generic overlap ("find", "time",
            # "call") appears in many bodies and must not count as
            # relevance; specific matched terms carry the weight.
            doc_by_name = {}
            df = {}
            for s in eligible_skills:
                feats = set(feat_fn(meta_doc_by_name.get(
                    s.name, f"{s.name} {s.trigger_description}")))
                if getattr(s, "body", ""):
                    feats |= set(feat_fn(s.body))
                doc_by_name[s.name] = feats
                for t in feats:
                    df[t] = df.get(t, 0) + 1
            import math as _math
            n_docs = max(1, len(doc_by_name))
            def _idf(t):
                return _math.log((n_docs + 1) / (df.get(t, 0) + 1)) + 0.1
            doc_feats = doc_by_name.get(top_skill.name, set())
            denom = sum(_idf(t) for t in q_feats)
            cov = (sum(_idf(t) for t in q_feats & doc_feats) / denom
                   if denom else 0.0)
            if cov < latin_min_coverage:
                return result([], "unknown",
                              note="latin coverage gate: top pick covers "
                                   f"{cov:.2f} of query features "
                                   f"(< {latin_min_coverage}); refused",
                              nearest=nearest, top_coverage=round(cov, 3))

    # Secondary members clear both the absolute relevance floor and half
    # the top raw score: a genuinely complementary second member may sit
    # below the primary bar, but never below the relevance floor itself.
    strong = [(adj, s) for adj, raw, s in eligible
              if raw >= max(eff_threshold, 0.5 * top_raw)]
    strong.sort(key=lambda x: (-x[0], x[1].name))
    # Substitute roles keep only their best member: style engines compete
    # for one voice, so several writing engines in one composition is noise.
    deduped, seen_write = [], False
    for adj, s in strong:
        if s.role == "write":
            if seen_write:
                continue
            seen_write = True
        deduped.append((adj, s))
    strong = deduped

    # Lineage subsumption: an offspring already carries its ancestors' genes,
    # so co-selecting an ancestor beside a selected descendant pays activation
    # twice for one capability. Transitive across generations; ancestors keep
    # their own niches for tasks where the descendant does not clear the bar.
    def ancestors(name: str) -> set:
        out, stack, visiting = set(), list(getattr(by_name.get(name), "parents", None) or []), {name}
        while stack:
            p = stack.pop()
            if p in out or p in visiting:
                continue
            out.add(p)
            par = by_name.get(p)
            if par is not None:
                stack.extend(getattr(par, "parents", None) or [])
        return out

    member_names = {s.name for _, s in strong}
    subsumed = set()
    for _, s in strong:
        for anc in ancestors(s.name):
            if anc in member_names and anc != s.name and s.name not in ancestors(anc):
                subsumed.add(anc)
    strong = [(adj, s) for adj, s in strong if s.name not in subsumed]
    subsumed_sorted = sorted(subsumed)

    roles = {s.role for _, s in strong}
    relevant = [(adj, raw, s) for adj, raw, s in eligible
                if raw >= eff_threshold and s.name not in subsumed]
    relevant.sort(key=lambda x: (-x[0], x[2].name))
    if len(strong) >= 2 and (len(roles) >= 2 or strong[1][0] >= 0.75 * strong[0][0]):
        chosen, complexity = list(strong[:4]), "complex"
    else:
        chosen, complexity = [(adj, s) for adj, _, s in relevant[:1]], "simple"

    # Context budget is a hard cap, exploration included: drop the
    # lowest-scoring members until within budget; if nothing in the chosen
    # set fits, try the best affordable relevant skill.
    over_budget = False
    while chosen and sum(act_cost(s) for _, s in chosen) > budget_chars:
        chosen.pop()
    if not chosen:
        affordable = sorted(
            [(adj, s) for adj, raw, s in eligible
             if raw >= eff_threshold and s.name not in subsumed
             and act_cost(s) <= budget_chars],
            key=lambda x: (-x[0], x[1].name))
        if affordable:
            chosen, complexity = affordable[:1], "simple"
    if not chosen and allow_oversize_single:
        relevant = sorted(
            [(adj, s) for adj, raw, s in eligible
             if raw >= eff_threshold and s.name not in subsumed],
            key=lambda x: (-x[0], x[1].name))
        if relevant:
            chosen, complexity, over_budget = relevant[:1], "simple", True
    if len(chosen) == 1:
        complexity = "simple"  # budget trimming reduced a composition to one
    if not chosen:
        return result([], "unknown",
                      note="no relevant skill fits within the context budget",
                      nearest=nearest, subsumed_parents=subsumed_sorted)

    composition = [{"skill": s.name, "role": s.role, "score": round(adj, 3),
                    "exploration": False, "quarantine_trial": False}
                   for adj, s in chosen]

    # Exploration quota (diversity protection): only genuinely unused budget,
    # only skills clearing the relevance gate, only under-sampled skills.
    if exploration_rate > 0 and rng.random() < exploration_rate:
        chosen_names = {c["skill"] for c in composition}
        used = sum(act_cost(by_name[c["skill"]]) for c in composition)
        gate = max(eff_threshold, 0.4 * top_raw)
        raw_by_name = {s.name: raw for _, raw, s in scored}
        adj_by_name = {s.name: adj for adj, _, s in scored}
        under = []
        for s in active:
            if s.name in chosen_names or raw_by_name[s.name] < gate:
                continue
            if used + act_cost(s) > budget_chars:
                continue
            if s.name in held_names:
                under.append(s)
                continue
            st = (ledger_stats or {}).get(s.name)
            if not ledger_stats:
                under.append(s)
            elif st is not None:
                if st.get("real_runs", st.get("runs", 0)) < 3:
                    under.append(s)
            else:
                under.append(s)
        if under:
            pick = rng.choice(under)
            composition.append({"skill": pick.name, "role": pick.role,
                                "score": round(adj_by_name[pick.name], 3),
                                "exploration": True,
                                "quarantine_trial": pick.name in held_names})

    composition.sort(key=lambda c: ROLE_ORDER.get(c["role"], 3))
    extra = {"subsumed_parents": subsumed_sorted,
             "quarantine_candidates": hold_candidates,
             "over_budget": over_budget}
    if over_budget:
        extra["note"] = ("selected the best relevant skill although its "
                         "activation cost exceeds the context budget")
    return result(composition, complexity, **extra)
