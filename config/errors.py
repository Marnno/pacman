"""Error raised by the configuration package."""


class ConfigError(Exception):
    """Fatal configuration error: the file cannot be used at all.

    Raised for file-level problems only (missing file, wrong extension,
    unreadable file, invalid JSON syntax, root that is not an object).
    Value-level problems never raise: they are clamped or replaced by a
    default and a warning is logged.
    """
