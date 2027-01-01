"""Removes common secret patterns from text before it is stored or sent to a language model.

This is a safety net. It finds well-known formats and `password=...` style assignments, not every secret.
"""

import re
from typing import Any

MARK = "[REDACTED]"

_WHOLE = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S),
    re.compile(r"\b(?:sk|pk|rk)[-_](?:[A-Za-z]+[-_])*[A-Za-z0-9_-]{16,}"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bglpat-[A-Za-z0-9_-]{16,}"),
    re.compile(r"\bxox[abeoprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(r"\bAIza[A-Za-z0-9_-]{35}"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]+"),
]

_BEARER = re.compile(r"(?i)\b(authorization\s*[:=]\s*[\"']?(?:bearer|basic|token)\s+)[A-Za-z0-9._~+/=-]{8,}")
_URL_PASSWORD = re.compile(r"(\b[a-z][a-z0-9+.-]*://[^\s:/@\"']*:)[^\s@\"']+(@)", re.I)

_KEY = (
    r"[\w.-]*(?:password|passwd|pwd|secret|api[_-]?key|access[_-]?key|private[_-]?key"
    r"|auth[_-]?token|access[_-]?token)[\w.-]*"
)
# A quoted value is a literal, so it is always removed.
_QUOTED = re.compile(rf"(?i)(\b{_KEY}[\"']?\s*(?:=>|:=|[:=])\s*)([\"'])(?!\s*\2)[^\"'\r\n]{{4,}}\2")
# An unquoted value is only removed in KEY=value form with an upper-case key, as in .env files and logs.
# Otherwise ordinary code such as `password = form.password` would lose its meaning.
_ENV = re.compile(
    r"(?m)(\b[A-Z0-9_]*(?:PASSWORD|PASSWD|PWD|SECRET|API_?KEY|ACCESS_?KEY|PRIVATE_?KEY|TOKEN)[A-Z0-9_]*\s*=\s*)"
    r"(?![\"'\[$]|\s|os\.|process\.|env\b)[^\s\"']{4,}"
)


def redact(text: str) -> tuple[str, int]:
    """Returns the cleaned text and how many values were removed."""
    total = 0
    for pattern in _WHOLE:
        text, n = pattern.subn(MARK, text)
        total += n
    for pattern, replacement in (
        (_BEARER, rf"\1{MARK}"),
        (_URL_PASSWORD, rf"\1{MARK}\2"),
        (_QUOTED, rf"\1\2{MARK}\2"),
        (_ENV, rf"\1{MARK}"),
    ):
        text, n = pattern.subn(replacement, text)
        total += n
    return text, total


def redact_value(value: Any) -> tuple[Any, int]:
    """Applies redact to every string inside a JSON value."""
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        cleaned = [redact_value(v) for v in value]
        return [c for c, _ in cleaned], sum(n for _, n in cleaned)
    if isinstance(value, dict):
        pairs = {k: redact_value(v) for k, v in value.items()}
        return {k: c for k, (c, _) in pairs.items()}, sum(n for _, n in pairs.values())
    return value, 0
