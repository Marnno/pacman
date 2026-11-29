"""
Defines values and allowed bounds for every configuration key.

This is the single place to edit when a default or a limit changes.
"""

from typing import Final
from dataclasses import dataclass


@dataclass(frozen=True)
class IntRule():
    """
    Validation rule for an integer key.

    Attributes:
        default: Value used when a key is missing or has a wrong type.
        minimum: Smallest accepted value (smaller values are clamped).
        maximum: Largest accepted value (larger values are clamped).
    """

    default: int
    minimum: int
    maximum: int


INT_RULES: Final[dict[str, IntRule]] = {
    "lives": IntRule(default=3, minimum=1, maximum=10),
    "pacgum": IntRule(default=42, minimum=1, maximum=10_000),
    "points_per_pacgum": IntRule(default=10, minimum=0, maximum=10_000),
    "points_per_super_pacgum": IntRule(default=50, minimum=0, maximum=10_000),
    "points_per_ghost": IntRule(default=200, minimum=0, maximum=100_000),

    "seed": IntRule(default=42, minimum=0, maximum=2**32 - 1),
    "level_max_time": IntRule(default=90, minimum=10, maximum=3_600),
    "edible_duration": IntRule(default=8, minimum=1, maximum=60),
    "ghost_respawn_delay": IntRule(default=5, minimum=1, maximum=60)
}


LEVEL_INT_RULES: Final[dict[str, IntRule]] = {
    "width": IntRule(default=21, minimum=7, maximum=60),
    "height": IntRule(default=21, minimum=7, maximum=40)
}


DEFAULT_HIGHSCORE_FILENAME: Final[str] = "highscores.json"
DEFAULT_CHEAT_MODE: Final[bool] = False

MIN_LEVELS: Final[int] = 10
MAX_LEVELS: Final[int] = 100


KNOWN_KEYS: Final[frozenset[str]] = frozenset(
    {*INT_RULES, "highscore_filename", "cheat_mode", "levels"}
)
