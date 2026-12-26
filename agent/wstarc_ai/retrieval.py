"""BM25-ish retrieval over the repo's guides and trusted-door cards.

Stdlib only, no embeddings service, no network. Retrieval finds the
closest published guide; it never invents law. Every hit carries its
provenance/expiry state so stale text is labelled, not silently used.
"""
from __future__ import annotations

import math
import pathlib
import re
from collections import Counter
from dataclasses import dataclass, field

from .provenance import Provenance, load_provenance

STOP = set("the a an and or of to in for on is are be with you your i it this "
           "that at by from as if not do does have has will can".split())
TOKEN = re.compile(r"[a-z0-9][a-z0-9-]*")


def repo_root() -> pathlib.Path:
    # agent/wstarc_ai/retrieval.py -> repo root is two levels up.
    return pathlib.Path(__file__).resolve().parents[2]


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN.findall((text or "").lower())
            if t not in STOP and len(t) > 2]


@dataclass
class Document:
    path: str            # repo-relative
    title: str
    text: str
    kind: str = "guide"  # guide | card
    tokens: Counter = field(default_factory=Counter)
    provenance: Provenance | None = None

    @property
    def length(self) -> int:
        return sum(self.tokens.values()) or 1

    def snippet(self, query_terms: list[str], width: int = 280) -> str:
        body = re.sub(r"<!--.*?-->", " ", self.text, flags=re.S)
        body = re.sub(r"\s+", " ", body)
        low = body.lower()
        positions = [low.find(t) for t in query_terms if low.find(t) >= 0]
        start = max(0, (min(positions) - 80) if positions else 0)
        text = body[start:start + width].strip()
        return ("..." if start else "") + text + "..."


class Index:
    """Small BM25 index (k1=1.5, b=0.75) over guides/ + trusted-doors/cards/."""

    def __init__(self, root: pathlib.Path | None = None):
        self.root = root or repo_root()
        self.docs: list[Document] = []
        self._load()
        self.avg_len = (sum(d.length for d in self.docs) / len(self.docs)
                        if self.docs else 1.0)
        self.df: Counter = Counter()
        for d in self.docs:
            self.df.update(d.tokens.keys())

    def _load(self) -> None:
        prov = load_provenance(self.root)
        for sub, kind in (("guides", "guide"), ("trusted-doors/cards", "card")):
            folder = self.root / sub
            if not folder.is_dir():
                continue
            for path in sorted(folder.glob("*.md")):
                text = path.read_text(encoding="utf-8", errors="replace")
                title = next((ln.lstrip("# ").strip() for ln in text.splitlines()
                              if ln.startswith("# ")), path.stem)
                rel = str(path.relative_to(self.root))
                # Title terms count triple: titles are the strongest signal.
                tokens = Counter(tokenize(text)) + Counter(
                    {t: 2 * c for t, c in Counter(tokenize(title)).items()})
                self.docs.append(Document(rel, title, text, kind, tokens,
                                          prov.get(rel)))

    def _idf(self, term: str) -> float:
        n, df = len(self.docs), self.df.get(term, 0)
        return math.log(1 + (n - df + 0.5) / (df + 0.5)) if df else 0.0

    def search(self, query: str, top: int = 3,
               kind: str | None = None) -> list[tuple[float, Document]]:
        terms = tokenize(query)
        if not terms or not self.docs:
            return []
        scored = []
        for doc in self.docs:
            if kind and doc.kind != kind:
                continue
            score = 0.0
            for term in terms:
                tf = doc.tokens.get(term, 0)
                if not tf:
                    continue
                denom = tf + 1.5 * (0.25 + 0.75 * doc.length / self.avg_len)
                score += self._idf(term) * tf * 2.5 / denom
            if score > 0:
                scored.append((round(score, 4), doc))
        scored.sort(key=lambda pair: (-pair[0], pair[1].path))
        return scored[:top]
