"""Rule-based masking of personal identifiers before text leaves the system (W2-D09)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_URL = re.compile(r"(?:https?://|www\.)[^\s<>\"']+", re.IGNORECASE)
_IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){3,7}(?:[ ]?[A-Z0-9]{1,4})?\b")
# Turkish-style and international numbers; the digit-count check below filters noise.
_PHONE = re.compile(r"(?<![\w])(?:\+|00)?\d[\d\s().\-]{8,17}\d(?![\w])")
_TCKN_CANDIDATE = re.compile(r"(?<!\d)\d{11}(?!\d)")


def _valid_tckn(value: str) -> bool:
    if len(value) != 11 or value[0] == "0":
        return False
    d = [int(c) for c in value]
    if ((sum(d[0:9:2]) * 7) - sum(d[1:8:2])) % 10 != d[9]:
        return False
    return sum(d[:10]) % 10 == d[10]


@dataclass
class MaskingResult:
    text: str
    # Counts per type only; masked values are never returned or logged.
    counts: dict[str, int] = field(default_factory=dict)


def mask_identifiers(text: str) -> MaskingResult:
    """Replace e-mail, URL, IBAN, T.C. kimlik no and phone numbers with placeholders."""

    counts: dict[str, int] = {}

    def apply(pattern: re.Pattern[str], placeholder: str, key: str, accept=None) -> None:
        nonlocal text

        def repl(match: re.Match[str]) -> str:
            if accept is not None and not accept(match.group(0)):
                return match.group(0)
            counts[key] = counts.get(key, 0) + 1
            return placeholder

        text = pattern.sub(repl, text)

    apply(_EMAIL, "[E-POSTA]", "email")
    apply(_URL, "[URL]", "url")
    apply(_IBAN, "[IBAN]", "iban")
    apply(_TCKN_CANDIDATE, "[KIMLIK-NO]", "national_id", accept=_valid_tckn)
    apply(
        _PHONE,
        "[TELEFON]",
        "phone",
        accept=lambda v: 10 <= sum(ch.isdigit() for ch in v) <= 15,
    )
    return MaskingResult(text=text, counts=counts)
