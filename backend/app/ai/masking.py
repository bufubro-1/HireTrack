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

# An employment period such as "01.2019 - 03.2021" has enough digits to look like a phone number.
_YEAR = r"(?:19[5-9]\d|20\d\d)"
_MONTH = r"(?:0?[1-9]|1[0-2])"
_DAY = r"(?:0?[1-9]|[12]\d|3[01])"
# year.month, or [[day.]month.]year
_DATE = rf"(?:{_YEAR}[./]{_MONTH}|(?:(?:{_DAY}[./])?{_MONTH}[./])?{_YEAR})"
_DATE_RANGE = re.compile(rf"(?<![\d./])({_DATE})[ \t]*[-–—][ \t]*({_DATE})(?![./\-–—]?\d)")


def _valid_tckn(value: str) -> bool:
    if len(value) != 11 or value[0] == "0":
        return False
    d = [int(c) for c in value]
    if ((sum(d[0:9:2]) * 7) - sum(d[1:8:2])) % 10 != d[9]:
        return False
    return sum(d[:10]) % 10 == d[10]


def _date_ranges(text: str) -> list[tuple[int, int]]:
    """Spans of date ranges that stand on their own and are therefore not part of a phone number.

    A range counts only when its years are in order and the text before it, on the same line and after the
    previous range, does not end in a digit or "+": "0532 2019-2021" stays one number and is masked.
    """

    spans: list[tuple[int, int]] = []
    previous_end = 0
    for match in _DATE_RANGE.finditer(text):
        first, last = (int(re.search(_YEAR, part).group()) for part in match.groups())
        # A line break is not stripped, so digits on an earlier line do not count.
        before = text[previous_end : match.start()].rstrip(" \t().-")
        if first <= last and not (before and (before[-1].isdigit() or before[-1] == "+")):
            spans.append(match.span())
            previous_end = match.end()
    return spans


@dataclass
class MaskingResult:
    text: str
    # Counts per type only; masked values are never returned or logged.
    counts: dict[str, int] = field(default_factory=dict)


def mask_identifiers(text: str) -> MaskingResult:
    """Replace e-mail, URL, IBAN, T.C. kimlik no and phone numbers with placeholders."""

    counts: dict[str, int] = {}

    def apply(pattern: re.Pattern[str], placeholder: str, key: str, accept=None, keep=None) -> None:
        nonlocal text

        def repl(match: re.Match[str]) -> str:
            if accept is not None and not accept(match.group(0)):
                return match.group(0)
            counts[key] = counts.get(key, 0) + 1
            return placeholder

        # The pattern runs only between the kept spans, so a kept span can neither be masked nor
        # join the digits on its two sides.
        pieces, position = [], 0
        for start, end in keep(text) if keep is not None else []:
            pieces += [pattern.sub(repl, text[position:start]), text[start:end]]
            position = end
        pieces.append(pattern.sub(repl, text[position:]))
        text = "".join(pieces)

    apply(_EMAIL, "[E-POSTA]", "email")
    apply(_URL, "[URL]", "url")
    apply(_IBAN, "[IBAN]", "iban")
    apply(_TCKN_CANDIDATE, "[KIMLIK-NO]", "national_id", accept=_valid_tckn)
    apply(
        _PHONE,
        "[TELEFON]",
        "phone",
        accept=lambda v: 10 <= sum(ch.isdigit() for ch in v) <= 15,
        keep=_date_ranges,
    )
    return MaskingResult(text=text, counts=counts)
