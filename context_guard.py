#!/usr/bin/env python3
"""
Context Guard — Pre-flight context-window validator for local & cloud inference.
Zero external dependencies; runs offline.
"""

from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import asdict, dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

OLLAMA_API_BASE = os.environ.get("OLLAMA_API_BASE", "http://127.0.0.1:11434")

WORKSPACE_DEFAULT_NUM_CTX = 8192
CONSERVATIVE_UNKNOWN_CTX = 2048
DEFAULT_OUTPUT_RESERVE = 1024
SAFETY_MARGIN = 0.10
HIGH_UTILISATION_PCT = 85.0
TRUNCATION_MARKER = "\n\n[... content truncated by ContextGuard to fit context window ...]"

_CODE_SYMBOLS = set("{}()[];=<>/_\\|#*`$:")


@dataclass
class GuardVerdict:
    status: str  # OK | WARN | BLOCK
    fits: bool
    model: str
    effective_num_ctx: int
    ctx_source: str
    est_system_tokens: int
    est_user_tokens: int
    est_total_prompt_tokens: int
    output_reserve_tokens: int
    utilisation_pct: float
    reasons: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        return asdict(self)


def _ollama_ps_probe(base_url: str = OLLAMA_API_BASE, timeout: float = 2.0) -> List[Dict]:
    """Return currently loaded models from Ollama /api/ps (empty on failure)."""
    try:
        with urllib.request.urlopen(f"{base_url}/api/ps", timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8")).get("models", []) or []
    except Exception:
        return []


class ContextGuard:
    def __init__(
        self,
        output_reserve_tokens: int = DEFAULT_OUTPUT_RESERVE,
        safety_margin: float = SAFETY_MARGIN,
        ps_probe: Optional[Callable[[], List[Dict]]] = None,
    ):
        self.output_reserve_tokens = output_reserve_tokens
        self.safety_margin = safety_margin
        self._ps_probe = ps_probe if ps_probe is not None else _ollama_ps_probe

    def estimate_tokens(self, text: str) -> int:
        """Conservative token estimate (~3.2 chars/token for code/dense text, ~4.0 for prose)."""
        if not text:
            return 0
        sample = text[:20000]
        symbol_ratio = sum(1 for c in sample if c in _CODE_SYMBOLS) / max(1, len(sample))
        chars_per_token = 3.2 if symbol_ratio >= 0.05 else 4.0
        return int((len(text) / chars_per_token) * (1.0 + self.safety_margin)) + 1

    def resolve_effective_ctx(self, model: str, requested_num_ctx: Optional[int]) -> Tuple[int, str]:
        if requested_num_ctx:
            return int(requested_num_ctx), "requested"
        for m in self._ps_probe():
            name = m.get("name") or m.get("model") or ""
            if name == model or name.split(":")[0] == model.split(":")[0]:
                ctx = m.get("context_length")
                if ctx:
                    return int(ctx), "loaded_runner"
        return CONSERVATIVE_UNKNOWN_CTX, "conservative_default"

    def validate_request(
        self,
        prompt: str,
        model: str,
        system_prompt: Optional[str] = None,
        requested_num_ctx: Optional[int] = None,
    ) -> GuardVerdict:
        sys_tokens = self.estimate_tokens(system_prompt or "")
        user_tokens = self.estimate_tokens(prompt)
        total = sys_tokens + user_tokens
        ctx, source = self.resolve_effective_ctx(model, requested_num_ctx)
        budget = max(0, ctx - self.output_reserve_tokens)
        util = round((total + self.output_reserve_tokens) / ctx * 100.0, 1) if ctx else 100.0

        reasons: List[str] = []
        recs: List[str] = []
        status = "OK"

        if source != "requested":
            status = "WARN"
            reasons.append(
                f"Implicit num_ctx: effective window resolved via {source} ({ctx} tokens)."
            )
            recs.append(f"Pass options.num_ctx={WORKSPACE_DEFAULT_NUM_CTX} explicitly.")

        if sys_tokens > budget:
            status = "BLOCK"
            reasons.append(
                f"Protected system preamble (~{sys_tokens} tok) alone exceeds budget ({budget} tok)."
            )
            recs.append("Shorten the system prompt.")
        elif total > budget:
            status = "BLOCK"
            reasons.append(
                f"Prompt (~{total} tok) + output reserve ({self.output_reserve_tokens}) exceeds "
                f"context window ({ctx})."
            )
            recs.append("Use ContextGuard.fit_to_budget() to trim dynamic content explicitly.")
        elif util >= HIGH_UTILISATION_PCT and status == "OK":
            status = "WARN"
            reasons.append(f"High context utilisation ({util}%).")

        return GuardVerdict(
            status=status,
            fits=status != "BLOCK",
            model=model,
            effective_num_ctx=ctx,
            ctx_source=source,
            est_system_tokens=sys_tokens,
            est_user_tokens=user_tokens,
            est_total_prompt_tokens=total,
            output_reserve_tokens=self.output_reserve_tokens,
            utilisation_pct=util,
            reasons=reasons,
            recommendations=recs,
        )

    def fit_to_budget(
        self,
        prompt: str,
        model: str,
        system_prompt: Optional[str] = None,
        requested_num_ctx: Optional[int] = None,
    ) -> Tuple[str, GuardVerdict]:
        """Trim ONLY dynamic user content (tail-first), preserving the protected system preamble."""
        verdict = self.validate_request(prompt, model, system_prompt, requested_num_ctx)
        if verdict.fits or verdict.est_system_tokens > verdict.effective_num_ctx - self.output_reserve_tokens:
            return prompt, verdict

        budget_tokens = (
            verdict.effective_num_ctx - self.output_reserve_tokens - verdict.est_system_tokens
            - self.estimate_tokens(TRUNCATION_MARKER)
        )
        ratio = max(0.0, budget_tokens / max(1, verdict.est_user_tokens))
        keep_chars = int(len(prompt) * ratio * 0.97)
        trimmed = prompt[:keep_chars] + TRUNCATION_MARKER

        new_verdict = self.validate_request(trimmed, model, system_prompt, requested_num_ctx)
        new_verdict.reasons.append(
            f"Dynamic content explicitly trimmed from ~{verdict.est_user_tokens} to "
            f"~{new_verdict.est_user_tokens} tokens; system preamble preserved."
        )
        return trimmed, new_verdict
