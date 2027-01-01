"""Builds Mermaid text from a validated result, so a diagram cannot fail because of the model's syntax."""

import re

from app.agents.schemas import ArchitectureResult

_SHAPES = {
    "client": ('(["', '"])'),
    "service": ('["', '"]'),
    "worker": ('[["', '"]]'),
    "database": ('[("', '")]'),
    "cache": ('[("', '")]'),
    "queue": ('>"', '"]'),
    "external": ('{{"', '"}}'),
}
_CARDINALITY = {"one_to_one": "||--||", "one_to_many": "||--o{", "many_to_many": "}o--o{"}


def _label(text: str) -> str:
    """Mermaid reads entity codes, so characters with a meaning in its syntax are written that way."""
    text = " ".join(text.split())[:80]
    return "".join(c if c.isalnum() or c in " .,/-+_" else f"#{ord(c)};" for c in text)


def _word(text: str, fallback: str) -> str:
    return re.sub(r"\W+", "_", text, flags=re.ASCII).strip("_")[:60] or fallback


def architecture(result: ArchitectureResult) -> str | None:
    if not result.components:
        return None
    ids = {c.name: f"n{i}" for i, c in enumerate(result.components)}
    lines = ["flowchart LR"]
    for c in result.components:
        start, end = _SHAPES[c.kind]
        lines.append(f"  {ids[c.name]}{start}{_label(c.name)}{end}")
    for link in result.connections:
        if link.source in ids and link.target in ids:
            label = f'|"{_label(link.label)}"|' if link.label.strip() else ""
            lines.append(f"  {ids[link.source]} -->{label} {ids[link.target]}")
    return "\n".join(lines)


def database(result: ArchitectureResult) -> str | None:
    if not result.database_entities:
        return None
    names = {e.name: _word(e.name, f"entity_{i}") for i, e in enumerate(result.database_entities)}
    lines = ["erDiagram"]
    for entity in result.database_entities:
        lines.append(f"  {names[entity.name]} {{")
        for field in entity.fields:
            key = {"primary": " PK", "foreign": " FK", "none": ""}[field.key]
            lines.append(f"    {_word(field.type, 'text')} {_word(field.name, 'field')}{key}")
        lines.append("  }")
    for r in result.relationships:
        if r.source in names and r.target in names:
            lines.append(f'  {names[r.source]} {_CARDINALITY[r.kind]} {names[r.target]} : ""')
    return "\n".join(lines)
