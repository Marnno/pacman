"""Ghost modes, Scatter/Chase timer and per-level rules of the original game.

Speeds are fractions of MAX_SPEED (in cells per second),
so ghosts keep the same speed ratio to Pacman as in the arcade game.
"""

import math
from dataclasses import dataclass
from enum import Enum, auto
from typing import Final


SPEED_FACTOR: Final[float] = 2 / 3
MAX_SPEED: Final[float] = 1.5 / 0.3 / 0.80 * SPEED_FACTOR
EYES_SPEED: Final[float] = 2.0
ORIGINAL_DOTS: Final[float] = 244


class GhostMode(Enum):
    """What a ghost is currently doing."""

    SCATTER = auto()
    CHASE = auto()
    FRIGHTENED = auto()
    EATEN = auto()


# (mode, duration in seconds)
Phase = tuple[GhostMode, float]

S, C, INF = GhostMode.SCATTER, GhostMode.CHASE, math.inf

_PHASE_1: Final[tuple[Phase, ...]] = (
    (S, 7), (C, 20), (S, 7), (C, 20), (S, 5), (C, 20), (S, 5), (C, INF)
)

_PHASE_2_4: Final[tuple[Phase, ...]] = (
    (S, 7), (C, 20), (S, 7), (C, 20), (S, 5), (C, 1033), (S, 1 / 60), (C, INF)
)

_PHASE_5_: Final[tuple[Phase, ...]] = (
    (S, 5), (C, 20), (S, 5), (C, 20), (S, 5), (C, 1037), (S, 1 / 60), (C, INF)
)


@dataclass(frozen=True)
class LevelRules:
    """Ghost behaviour for one level.

    Attributes:
        phases: Scatter / Chase timings.
        pacman_speed: Pacman's speed in the original (reference).
        ghost_speed: Normal ghost speed.
        frightened_speed: Ghost speed while blue.
        elroy: Two (dots_left_ratio, speed) steps for Blinky.
    """

    phases: tuple[Phase, ...]
    pacman_speed: float
    ghost_speed: float
    frightened_speed: float
    elroy: tuple[tuple[float, float], tuple[float, float]]

    def player_speed(self) -> float:
        """Pacman's speed on this level, in cells per second"""
        return MAX_SPEED * self.pacman_speed


def _dots(count: int) -> float:
    """Convert an original dot count into a ratio of remaining dots"""
    return count / ORIGINAL_DOTS


def rules_for_level(index: int) -> LevelRules:
    """Rules of a level.

    Args:
        index: Level index, starting at 0.

    Returns:
        The LevelRules of that level.
    """
    level = index + 1
    if level == 1:
        return LevelRules(_PHASE_1, 0.80, 0.75, 0.50,
                          ((_dots(30), 0.80), (_dots(10), 0.85)))
    if level == 2:
        return LevelRules(_PHASE_2_4, 0.90, 0.85, 0.55,
                          ((_dots(30), 0.90), (_dots(15), 0.95)))
    if level <= 4:
        return LevelRules(_PHASE_2_4, 0.90, 0.85, 0.55,
                          ((_dots(40), 0.90), (_dots(20), 0.95)))
    return LevelRules(_PHASE_5_, 0.90, 0.85, 0.55,
                      ((_dots(40), 1.00), (_dots(20), 1.05)))


class ModeSchedule:
    """Alternates Scatter and Chase following the original timings.

    The caller pauses it (does not update it) while ghosts are frightened.
    """

    def __init__(self, phases: tuple[Phase, ...]) -> None:
        """Start at the first phase.

        Args: Sequence of phases, the last one lasting forever.
            phases: Sequence of phases, the last one lasting forever.
        """
        self._phases = phases
        self._index = 0
        self._elapsed = 0.0

    @property
    def mode(self) -> GhostMode:
        """Mode of the current phase."""
        return self._phases[self._index][0]

    def restart(self) -> None:
        """Go back to the first phase (new level or life lost)"""
        self._index = 0
        self._elapsde = 0.0

    def update(self, dt: float) -> bool:
        """Advance the timer.

        Args:
            dt: Elapsed time in seconds.

        Returns:
            True if the mode changed (ghosts must turn back).
        """
        changed = False
        self._elapsed += max(dt, 0.0)
        while self._index < len(self._phases) - 1:
            duration = self._phases[self._index][1]
            if math.isinf(duration) or self._elapsed < duration:
                break
            self._elapsed -= duration
            self._index += 1
            changed = True
        return changed
