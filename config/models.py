"""Typed, immutable objects describing a validated configuration."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LevelConfig:
    """Settings for a single level.

    Attributes:
        width: Maze width in cells.
        height: Maze height in cells.
    """

    width: int
    height: int


@dataclass(frozen=True)
class GameConfig:
    """Whole game configuration, already validated.

    Every field is guaranteed to have the right type and to be inside its
    allowed bounds, so the rest of the game never has to re-check it.

    Attributes:
        highscore_filename: Path of the JSON file storing highscores.
        levels: Ordered levels (at least ``MIN_LEVELS``).
        lives: Lives at the start of a game.
        pacgum: Number of pacgums placed per level.
        points_per_pacgum: Score for a pacgum.
        points_per_super_pacgum: Score for a super-pacgum.
        points_per_ghost: Score for an edible ghost.
        seed: Seed of the first maze (later mazes are random).
        level_max_time: Time limit of a level, in seconds.
        edible_duration: Seconds ghosts stay edible.
        ghost_respawn_delay: Seconds before an eaten ghost respawns.
        cheat_mode: Whether cheat keys are enabled.
    """

    highscore_filename: str
    levels: tuple[LevelConfig, ...]
    lives: int
    pacgum: int
    points_per_pacgum: int
    points_per_super_pacgum: int
    points_per_ghost: int
    seed: int
    level_max_time: int
    edible_duration: int
    ghost_respawn_delay: int
    cheat_mode: bool
