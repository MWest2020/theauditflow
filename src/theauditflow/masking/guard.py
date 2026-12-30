"""The guard in front of every provider (ADR 0014): layers 1 and 2 run again over each outgoing request,
our own placeholders blanked; a value they still find refuses the request with `MaskingRefused`, which no
fallback catches. The recogniser is not re-run here; its coverage is measured by the evaluation."""

from __future__ import annotations

from theauditflow.llm.port import LlmProvider, LlmRequest, LlmResponse, MaskingRefused
from theauditflow.masking.mask import Masker


class GuardedProvider:
    def __init__(self, inner: LlmProvider, masker: Masker) -> None:
        self.inner, self.masker = inner, masker
        self.name = inner.name  # the cache key stays the provider's
        self.workers = int(getattr(inner, "workers", 0))
        self.batch = bool(getattr(inner, "batch", False))
        self.refused = 0

    def complete(self, req: LlmRequest) -> LlmResponse:
        hits = self.masker.residual(req.user_content)
        if hits:
            self.refused += 1
            raise MaskingRefused(hits)
        return self.inner.complete(req)
