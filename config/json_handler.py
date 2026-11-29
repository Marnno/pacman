"""
Read a configuration file: comments removal and JSON parsing

Doesn't look at the keys or values.
Only tries to turn a file into a Python dict.
"""

import json
from pathlib import Path
from config.errors import ConfigError


def strip_comments(text: str) -> str:
    """Remove comments from a JSON text, outside of string literals.

    Supported styles: ``# ...`` and ``// ...`` (until end of line) and
    ``/* ... */`` (block). A ``#`` or ``//`` inside a JSON string such as
    ``"http://x`` is kept. Newlines are preserved so that JSON error
    messages still points to the right line of the original file.

    Args:
        text: Rax content of the configuration file.

    Returns:
        ConfigError: If a ``/*`` block comment is never closed.
    """

    out: list[str] = []
    i = 0
    length = len(text)
    in_string = False
    while i < length:
        char = text[i]
        if in_string:
            out.append(char)
            if char == "\\" and i + 1 < length:
                out.append(text[i + 1])
                i += 2
                continue
            if char == '"':
                in_string = False
            i += 1
        elif char == '"':
            in_string = True
            out.append(char)
            i += 1
        elif char == '#' or text.startswith("//", i):
            end = text.find("\n", i)
            i = length if end == -1 else end
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            if end == -1:
                line = text.count("\n", 0, i) + 1
                raise ConfigError(f"line {line}: unterminated /* comment")
            out.append(" " + "\n" * text.count("\n", i, end))
            i = end + 2
        else:
            out.append(char)
            i += 1
    return "".join(out)
