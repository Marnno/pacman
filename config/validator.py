"""Turns a raw dict into a safe GameConfig.

Rule applied everywhere: never raise, never crash.
    - missing key      -> default value + warning
    - wrong type       -> default value + warning
    - out of bounds    -> clamped to the nearest bound + warning
    - unknown key      -> ignored + warning (helps catch typos)
"""

from __future__ import annotations
import difflib
import logging
from collections.abc import Mapping

from config.defaults import (
    DEFAULT_CHEAT_MODE,
    DEFAULT_HIGHSCORE_FILENAME,
    INT_RULES,
    KNOWN_KEYS,
    LEVEL_INT_RULES,
    MAX_LEVELS,
    MIN_LEVELS,
    IntRule
)
from config.models import GameConfig, LevelConfig

logger = logging.getLogger("config")


def read_int(
        data: Mapping[str, object], key: str, rule: IntRule, where: str
) -> int:
    """Read an integer key, falling back to a default or clamping.

    Args:
        data: JSON object containing the key.
        key: Name of the key.
        rule: Default and bounds for this key.
        where: Location used in log messages (e.g. ``"levels[2]"``).

    Returns:
        A valid integer within ``[rule.minimum, rule.maximum]``.
    """
    if key not in data:
        logger.warning(
            "%s: missing '%s', using default %d", where, key, rule.default
        )
        return rule.default
    value = data[key]

    if isinstance(value, bool) or not isinstance(value, int):
        logger.warning(
            "%s: '%s' must be an integer, got %r, using default %d",
            where, key, value, rule.default
        )
        return rule.default
    if value < rule.minimum or value > rule.maximum:
        clamped = max(rule.minimum, min(value, rule.maximum))
        logger.warning(
            "%s: '%s'=%d out of range [%d, %d], clamped to %d",
            where, key, value, rule.minimum, rule.maximum, clamped
        )
        return clamped

    return value


def read_bool(
        data: Mapping[str, object], key: str, default: bool, where: str
) -> bool:
    """Read a boolean key (``true``/``false`` in JSON).

    Args:
        data: JSON object containing the key.
        key! Name of the key.
        default: Value used when missing or invalid.
        where: Location used in log messages.

    Returns:
        The boolean value, or ``default``.
    """
    if key not in data:
        logger.info("%s: missing '%s', using default %s", where, key, default)
        return default
    value = data[key]
    if not isinstance(value, bool):
        logger.warning(
            "%s: '%s' must be true or false, got %r, using default %s",
            where, key, value, default
        )
        return default

    return value


def read_filename(
        data: Mapping[str, object], key: str, default: str, where: str
) -> str:
    """Read a non-empty file name ending with ``.json``.

    Args:
        data: JSON object containing the key.
        key: Name of the key.
        default: Value used when missing or invalid.
        where: Location used in log messages.

    Returns:
        A usable file name.
    """
    if key not in data:
        logger.warning(
            "%s: missing '%s', using default '%s', where, key, default"
        )
        return default
    value = data[key]
    if (
        not isinstance(value, str)
        or not value.strip()
        or not value.strip().lower().endswith(".json")
    ):
        logger.warning(
            "%s: '%s' must be a non-empty .json fule name, got %r, "
            "using default '%s'",
            where, key, value, default
        )
        return default

    return value.strip()


def default_level() -> LevelConfig:
    """Build a level using only default values.

    Returns:
        A level with the default width and height.
    """
    return LevelConfig(
        width=LEVEL_INT_RULES["width"].default,
        height=LEVEL_INT_RULES["height"].default
    )


def read_level(raw: object, index: int) -> LevelConfig:
    """Validate one entry of the ``levels`` array.

    Args:
        raw: The JSON value found at ``levels[index]``.
        index: Position in the array (for log messages).

    Returns:
        A valid LevelConfig.
    """
    where = f"levels[{index}]"
    if not isinstance(raw, dict):
        logger.warning(
            "%s: must be an object like {\"width\": 21, \"height\": 15}, "
            "got %r, using default level", where, raw
        )
        return default_level()
    warn_unknown_keys(raw, frozenset(LEVEL_INT_RULES), where)

    return LevelConfig(
        width=read_int(raw, "width", LEVEL_INT_RULES["width"], where),
        height=read_int(raw, "height", LEVEL_INT_RULES["height"], where)
    )


def read_levels(data: Mapping[str, object]) -> tuple[LevelConfig, ...]:
    """Validate the ``levels`` array and enforce the level count.

    Args:
        data: Root JSON object.

    Returns:
        Between ``MIN_LEVELS`` and ``MAX_LEVELS`` valid levels.
    """
    raw = data.get("levels")
    if raw is None:
        logger.warning(
            "config: missing 'levels', using %d default levels", MIN_LEVELS
        )
        return tuple(default_level() for _ in range(MIN_LEVELS))
    if not isinstance(raw, list):
        logger.warning(
            "config: 'levels' must be an array, got %r, "
            "using %d default levels", raw, MIN_LEVELS
        )
        return tuple(default_level() for _ in range(MIN_LEVELS))

    levels = [read_level(item, i) for i, item in enumerate(raw)]
    if len(levels) < MIN_LEVELS:
        logger.warning(
            "config: %d level(s) given, at least %d required, "
            "adding %d default level(s)",
            len(levels), MIN_LEVELS, MIN_LEVELS - len(levels)
        )
        levels.extend(
            default_level() for _ in range(MIN_LEVELS - len(levels))
        )
    elif len(levels) > MAX_LEVELS:
        logger.warning(
            "config: %d levels given, keeping the first %d",
            len(levels), MAX_LEVELS
        )
        levels = levels[:MAX_LEVELS]

    return tuple(levels)


def warn_unknown_keys(
        data: Mapping[str, object], known: frozenset[str], where: str
) -> None:
    """Log every key that is not understood, with a suggestion if close.

    Args:
        data: JSON object to inspect.
        known: Keys accepted at this level.
        where: Location used in log messages.
    """
    for key in data:
        if key in known:
            continue
        guess = difflib.get_close_matches(key, known, n=1)
        hint = f" (did you mean '{guess[0]}'?)" if guess else ""
        logger.warning("%s: unknown key '%s' ignored%s", where, key, hint)


def build_config(data: Mapping[str, object]) -> GameConfig:
    """Validate a raw configuration dict.

    Args:
        data: Root JSON object returned by ``read_config_file``.

    Returns:
        A fully valid GameConfig. This function never raises.
    """
    where = "config"
    warn_unknown_keys(data, KNOWN_KEYS, where)
    ints = {
        key: read_int(data, key, rule, where)
        for key, rule in INT_RULES.items()
    }
    return GameConfig(
        highscore_filename=read_filename(
            data, "highscore_filename", DEFAULT_HIGHSCORE_FILENAME, where
        ),
        levels=read_levels(data),
        lives=ints["lives"],
        pacgum=ints["pacgum"],
        points_per_pacgum=ints["points_per_pacgum"],
        points_per_super_pacgum=ints["points_per_super_pacgum"],
        points_per_ghost=ints["points_per_ghost"],
        seed=ints["seed"],
        level_max_time=ints["level_max_time"],
        edible_duration=ints["edible_duration"],
        ghost_respawn_delay=ints["ghost_respawn_delay"],
        cheat_mode=read_bool(data, "cheat_mode", DEFAULT_CHEAT_MODE, where)
    )
