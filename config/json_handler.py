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


def _reject_constant(name: str) -> float:
    """Refuse NaN / Infinity, which Python's json accepts by default.

    Args:
        name: The constant found in the file.

    Raises:
        ValueError: Always.
    """
    raise ValueError(f"'{name}' is not a valid JSON value")


def read_config_file(path: str | Path) -> dict[str, object]:
    """Load a configuration file into a dict.

    Args:
        path: Path given on the command line.

    Returns:
        The root JSON object, commments removed.

    Raises:
        ConfigError: For any problem that makes file unusable.
    """
    file_path = Path(path)
    if file_path.suffix.lower() != ".json":
        raise ConfigError(f"'{path}': config file must be a .json file")
    try:
        with file_path.open('r', encoding='utf-8') as file:
            raw_text = file.read()
    except FileNotFoundError:
        raise ConfigError(f"'{path}': file not found") from None
    except IsADirectoryError:
        raise ConfigError(f"'{path}': is a directory") from None
    except PermissionError:
        raise ConfigError(f"'{path}': permission denied") from None
    except UnicodeDecodeError:
        raise ConfigError(f"'{path}': file is not valid UTF-8") from None
    except OSError as exc:
        raise ConfigError(f"'{path}': cannot read ({exc.strerror})") from None

    text = strip_comments(raw_text)
    if not text.strip():
        raise ConfigError(f"'{path}': file is empty (only comments?)")
    try:
        data: object = json.loads(text, parse_constant=_reject_constant)
    except json.JSONDecodeError as e:
        raise ConfigError(
            f"'{path}' line {e.lineno}, column {e.colno}: "
            f"invalid JSON ({e.msg})"
        ) from None
    except (ValueError, RecursionError) as e:
        raise ConfigError(f"'{path}': invalid JSON ({e})") from None

    if not isinstance(data, dict):
        raise ConfigError(
            f"'{path}': root must be a JSON object {{...}}, "
            f"got {type(data).__name__}"
        )
    return data
