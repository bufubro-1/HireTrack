"""Provider factory for the durable worker (#99, #142): the one place that turns settings into a provider.

- Nothing is selected by default and there is no mock option: ``AI_PROVIDER`` must be exactly
  ``gemini``, and the key and both model IDs must be set. Any problem raises
  ``ProviderConfigurationError`` before anything is built or any request is made.
- The error names settings only. It never carries the key, a model ID, a driver or library message,
  and it has no cause, so a caller can log it as it is.
- The transport is the HTTPX transport of #165 with the key held as a secret value; the provider's call
  bound is the worker policy's (90 s in ``INITIAL_MVP_POLICY``), so the worker's own check against
  the policy passes by construction.
- Building makes no request and resolves no name.

It is not a rate-limit policy: after a 429 the worker's loop still moves on to the next job, and the
12-request budget of the smoke test is not applied here. That needs its own decision.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from pydantic import SecretStr

from app.ai.gemini import GeminiProvider
from app.ai.gemini_transport import HttpxTransport
from app.worker_policy import INITIAL_MVP_POLICY, WorkerPolicy

_MODEL_ID = re.compile(r"[A-Za-z0-9_.-]{1,120}")  # the path-safe token the transport accepts


class ProviderConfigurationError(Exception):
    """The AI provider configuration is missing or invalid; the message names settings only."""


def build_provider(
    settings: Any,
    *,
    policy: WorkerPolicy = INITIAL_MVP_POLICY,
    transport_factory: Callable[..., Any] = HttpxTransport,
) -> GeminiProvider:
    if not isinstance(policy, WorkerPolicy):
        raise TypeError("policy must be a WorkerPolicy")
    missing: list[str] = []
    invalid: list[str] = []

    selected = getattr(settings, "ai_provider", None)
    if selected is None:
        missing.append("AI_PROVIDER")
    elif selected != "gemini":
        invalid.append("AI_PROVIDER")

    secret = getattr(settings, "gemini_api_key", None)
    key = secret.get_secret_value() if isinstance(secret, SecretStr) else None
    if not key:
        missing.append("GEMINI_API_KEY")

    models: dict[str, str] = {}
    for attribute, name in (("gemini_model_id", "GEMINI_MODEL_ID"), ("gemini_embedding_model_id", "GEMINI_EMBEDDING_MODEL_ID")):
        value = getattr(settings, attribute, None)
        if not value:
            missing.append(name)
        elif not isinstance(value, str) or _MODEL_ID.fullmatch(value) is None:
            invalid.append(name)
        else:
            models[attribute] = value

    transport = None
    if key:  # checked even when something else is wrong, so one run names every invalid setting
        try:
            transport = transport_factory(api_key=SecretStr(key))
        except ValueError:  # the transport refuses a key that is not header-safe
            invalid.append("GEMINI_API_KEY")
    if missing or invalid:
        parts = []
        if missing:
            parts.append("missing " + ", ".join(missing))
        if invalid:
            parts.append("invalid " + ", ".join(invalid))
        raise ProviderConfigurationError("AI provider configuration: " + "; ".join(parts)) from None

    return GeminiProvider(
        model_id=models["gemini_model_id"],
        embedding_model_id=models["gemini_embedding_model_id"],
        transport=transport,
        timeout_seconds=policy.provider_timeout_seconds,
    )
