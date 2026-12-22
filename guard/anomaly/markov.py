"""First-order Markov sequence anomaly model with Laplace smoothing. Owner: AI-2.

See docs/TEAM_TASKS.md (AI-2) and P1-G.
"""

from __future__ import annotations

import math
from collections import defaultdict
from pathlib import Path

import joblib
import numpy as np

from guard.anomaly.tokens import UNKNOWN_TOKEN

# Exact Arabic translations for common rare transitions (no raw tokens exposed).
_ARABIC_PAIR_MAP: dict[tuple[str, str], str] = {
    ("APPROVED", "pair=new"): "موافقة من زوج موظفين لم يعملا معاً من قبل",
    ("CREATED", "ben=new"): "تحويل إلى مستفيد جديد لم يظهر في السجل السابق",
}


def _translate_transition(prev_tok: str, next_tok: str) -> str:
    """Translate a (prev_tok, next_tok) transition into a readable Arabic phrase."""
    if "h=night" in prev_tok and next_tok == "pair=new":
        return "موافقة ليلية من زوج موظفين لم يعملا معاً من قبل"
    if "h=night" in next_tok:
        return "خطوة عملية نُفِّذت في ساعات الليل غير المعتادة"
    if "h=evening" in next_tok:
        return "خطوة عملية نُفِّذت خارج ساعات العمل الرسمية"
    prev_type = prev_tok.split("|", 1)[0]
    if (prev_type, next_tok) in _ARABIC_PAIR_MAP:
        return _ARABIC_PAIR_MAP[(prev_type, next_tok)]
    if next_tok == "pair=new":
        return "موافقة من زوج موظفين غير معتاد"
    if next_tok == "ben=new":
        return "تحويل إلى مستفيد جديد غير مألوف"
    if next_tok == UNKNOWN_TOKEN or prev_tok == UNKNOWN_TOKEN:
        return "نمط تسلسل غير مرئي في بيانات التدريب"
    return "تسلسل عمليات غير مألوف مقارنة بالسلوك التاريخي"


class MarkovModel:
    """Per-service first-order Markov chain over tokenized payment chains."""

    def __init__(self, alpha: float = 1.0) -> None:
        self.alpha = alpha
        self.counts: dict[str, dict[str, dict[str, int]]] = {}
        self.row_totals: dict[str, dict[str, int]] = {}
        self.vocab: dict[str, set[str]] = {}
        self.train_scores: np.ndarray = np.array([], dtype=np.float64)

    def fit(self, chains_by_service: dict[str, list[list[str]]]) -> MarkovModel:
        """Fit transition counts and store training raw-score distribution."""
        self.counts = {}
        self.row_totals = {}
        self.vocab = {}

        all_chains: list[tuple[str, list[str]]] = []
        for service_id, chains in chains_by_service.items():
            svc_counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
            svc_totals: dict[str, int] = defaultdict(int)
            svc_vocab: set[str] = {UNKNOWN_TOKEN}

            for tokens in chains:
                all_chains.append((service_id, tokens))
                for tok in tokens:
                    svc_vocab.add(tok)
                for i in range(len(tokens) - 1):
                    src, dst = tokens[i], tokens[i + 1]
                    svc_counts[src][dst] += 1
                    svc_totals[src] += 1

            self.counts[service_id] = {k: dict(v) for k, v in svc_counts.items()}
            self.row_totals[service_id] = dict(svc_totals)
            self.vocab[service_id] = svc_vocab

        scores = [self.score_raw(tokens, service_id=svc) for svc, tokens in all_chains if tokens]
        self.train_scores = np.sort(np.array(scores, dtype=np.float64))
        return self

    def _service_from_tokens(self, tokens: list[str]) -> str:
        if tokens and tokens[0].startswith("<START>|"):
            parts = tokens[0].split("|")
            if len(parts) >= 2:
                return parts[1]
        return next(iter(self.counts.keys()), "default")

    def _transition_nll(self, service_id: str, src: str, dst: str) -> float:
        svc_vocab = self.vocab.get(service_id)
        if not svc_vocab:
            return 5.0
        src_mapped = src if src in svc_vocab else UNKNOWN_TOKEN
        dst_mapped = dst if dst in svc_vocab else UNKNOWN_TOKEN
        v_size = len(svc_vocab)
        cnt = self.counts.get(service_id, {}).get(src_mapped, {}).get(dst_mapped, 0)
        total = self.row_totals.get(service_id, {}).get(src_mapped, 0)
        prob = (cnt + self.alpha) / (total + self.alpha * v_size)
        return -math.log(prob)

    def score_raw(self, tokens: list[str], *, service_id: str | None = None) -> float:
        """Compute mean negative log-probability across all transitions in *tokens*."""
        if len(tokens) < 2:
            return 0.0
        svc = service_id or self._service_from_tokens(tokens)
        total_nll = 0.0
        n_trans = len(tokens) - 1
        for i in range(n_trans):
            total_nll += self._transition_nll(svc, tokens[i], tokens[i + 1])
        return total_nll / n_trans

    def score(self, tokens: list[str], *, service_id: str | None = None) -> tuple[float, list[str]]:
        """Return ``(percentile_rank_0_to_1, top_2_arabic_factors)``."""
        if len(tokens) < 2:
            return 0.0, []
        svc = service_id or self._service_from_tokens(tokens)
        transitions: list[tuple[float, str, str]] = []
        for i in range(len(tokens) - 1):
            src, dst = tokens[i], tokens[i + 1]
            transitions.append((self._transition_nll(svc, src, dst), src, dst))
        raw = sum(t[0] for t in transitions) / len(transitions)

        if self.train_scores.size == 0:
            pct = 0.0
        else:
            rank = int(np.searchsorted(self.train_scores, raw, side="right"))
            pct = min(1.0, max(0.0, rank / self.train_scores.size))

        transitions.sort(key=lambda item: item[0], reverse=True)
        factors: list[str] = []
        for _nll, src, dst in transitions:
            phrase = _translate_transition(src, dst)
            if phrase not in factors:
                factors.append(phrase)
            if len(factors) >= 2:
                break
        return float(pct), factors

    def save(self, path: str | Path) -> None:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, out)

    @classmethod
    def load(cls, path: str | Path) -> MarkovModel:
        model = joblib.load(Path(path))
        if not isinstance(model, cls):
            raise TypeError(f"Expected MarkovModel at {path}")
        return model
