"""Front matter parser.

Accepts a strict subset of YAML so every page stays valid for GitHub's own
front-matter rendering:

    key: plain value
    key: "double-quoted value with JSON escapes"
    key:
      - list item

Anything else is an error rather than a guess. A plain value that YAML would
read differently (a ': ' or ' #' inside it, or a leading special character)
must be double-quoted.
"""
import json
import re

from .errors import BuildError

_KEY = re.compile(r"^([a-z][a-z_]*):(?:[ ]+(.*))?$")
_ITEM = re.compile(r"^  - (.+)$")
_SPECIAL_START = set("[]{}&*!|>'\"%@`#,?:-")


def _scalar(raw, where):
    raw = raw.rstrip()
    if raw.startswith('"'):
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise BuildError(f"{where}: invalid double-quoted value ({exc.msg})") from None
        if not isinstance(value, str):
            raise BuildError(f"{where}: expected a string")
        return value
    if raw[0] in _SPECIAL_START or ": " in raw or raw.endswith(":") or " #" in raw:
        raise BuildError(f"{where}: put this value in double quotes: {raw!r}")
    return raw


def split(text, path):
    """Return (meta, body) for a Markdown file that starts with front matter."""
    if not text.startswith("---\n"):
        raise BuildError(f"{path}: missing front matter (the file must start with '---')")
    end = text.find("\n---\n", 3)
    if end == -1:
        raise BuildError(f"{path}: front matter is not closed with '---'")
    head, body = text[4:end], text[end + 5:]
    meta, key = {}, None
    for lineno, line in enumerate(head.split("\n"), start=2):
        where = f"{path}:{lineno}"
        if not line.strip():
            continue
        match = _KEY.match(line)
        if match:
            key = match.group(1)
            if key in meta:
                raise BuildError(f"{where}: duplicate key {key!r}")
            meta[key] = _scalar(match.group(2), where) if match.group(2) else []
            continue
        match = _ITEM.match(line)
        if match and key is not None and isinstance(meta[key], list):
            meta[key].append(_scalar(match.group(1), where))
            continue
        raise BuildError(f"{where}: unsupported front matter line {line!r}")
    return meta, body
