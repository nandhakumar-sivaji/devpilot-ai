"""Source code structure through Tree-sitter. Nothing here runs the code."""

from functools import lru_cache
from pathlib import PurePosixPath

import tree_sitter_go
import tree_sitter_java
import tree_sitter_javascript
import tree_sitter_python
import tree_sitter_typescript
from tree_sitter import Language, Node, Parser

_GRAMMARS = {
    "python": tree_sitter_python.language,
    "javascript": tree_sitter_javascript.language,
    "typescript": tree_sitter_typescript.language_typescript,
    "tsx": tree_sitter_typescript.language_tsx,
    "java": tree_sitter_java.language,
    "go": tree_sitter_go.language,
}
_SUFFIXES = {
    ".py": "python",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".mts": "typescript",
    ".tsx": "tsx",
    ".java": "java",
    ".go": "go",
}
_DEFINITIONS = {
    "function_definition",
    "class_definition",
    "function_declaration",
    "generator_function_declaration",
    "class_declaration",
    "method_definition",
    "method_declaration",
    "constructor_declaration",
    "interface_declaration",
    "enum_declaration",
    "type_spec",
}


@lru_cache
def _language(name: str) -> Language:
    return Language(_GRAMMARS[name]())


def _errors(node: Node) -> int:
    if not node.has_error:
        return 0
    return int(node.is_error or node.is_missing) + sum(_errors(c) for c in node.children)


def detect_language(filename: str, code: str) -> str | None:
    """Uses the file extension. Without one, picks the grammar that parses the code without errors."""
    suffix = PurePosixPath(filename.replace("\\", "/")).suffix.lower()
    if suffix:
        return _SUFFIXES.get(suffix)
    source = code.encode()
    for name in ("python", "typescript", "tsx", "java", "go"):
        if not Parser(_language(name)).parse(source).root_node.has_error:
            return name
    return None


def syntax_errors(language: str, code: str) -> int:
    return _errors(Parser(_language(language)).parse(code.encode()).root_node)


def outline(language: str, code: str, limit: int = 80) -> list[str]:
    """The functions and classes of a file with their lines, for example `function_definition total: 3-9`."""
    found: list[str] = []
    stack = [Parser(_language(language)).parse(code.encode()).root_node]
    while stack and len(found) < limit:
        node = stack.pop()
        if node.type in _DEFINITIONS:
            name = node.child_by_field_name("name")
            label = name.text.decode() if name and name.text else "(unnamed)"
            found.append(f"{node.type} {label}: {node.start_point.row + 1}-{node.end_point.row + 1}")
        stack.extend(reversed(node.children))
    return found


def numbered(code: str) -> str:
    return "\n".join(f"{i}| {line}" for i, line in enumerate(code.splitlines(), 1))
