"""Pacgums (small dots) and super-pacgums (power pellets)."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..config import GameConfig
from ..entities import Position


@dataclass(frozen=True)
class EatResult:
    """What eating a pacgum gives to the game.

    Attributes:
        points: Score to add to the player's score.
        power_duration: Seconds during which ghosts become edible
            (0 means no effect).
    """

    points: int
    power_duration: float = 0.0


NOTHING = EatResult(points=0)


@dataclass
class Pacgum:
    """A small dot placed in a corridor.
 
    Attributes:
        pos: Position of the pacgum in the maze, as (x, y).
        points: Score awarded to the player for eating it.
        eaten: Whether it has already been eaten (not settable at
            creation: a pacgum always starts uneaten).
    """
    pos: Position
    points: int
    eaten: bool = field(default=False, init=False)
 
    @classmethod
    def from_config(cls, pos: Position, config: GameConfig) -> Pacgum:
        """Create a pacgum worth the number of points set in the config.
 
        Args:
            pos: Position in the maze, as (x, y).
            config: Validated game configuration.
 
        Returns:
            A new, uneaten pacgum.
        """
        return cls(pos, points=config.points_per_pacgum)
 
    def eat(self) -> EatResult:
        """Mark the pacgum as eaten and return its reward.
 
        Returns:
            The reward, or "NOTHING" if it was already eaten.
        """
        if self.eaten:
            return NOTHING
        self.eaten = True
        return self._reward()
 
    def _reward(self) -> EatResult:
        """Reward given the first time it is eaten (subclass hook)."""
        return EatResult(points=self.points)


@dataclass
class SuperPacgum(Pacgum):
    """A power pellet: worth more and makes ghosts edible for a while.

    Attributes:
        power_duration: Seconds during which ghosts are edible.
    """

    power_duration: float

    @classmethod
    def from_config(cls, pos: Position,
                    config: GameConfig) -> SuperPacgum:
        """Create a super-pacgum using the config's points and duration.

        Args:
            pos: Position in the maze, as (x, y).
            config: Validated gmae configuration.

        Returns:
            A new, uneaten super-pacgum.
        """
        return cls(pos, points=config.points_per_super_pacgum,
                   power_duration=config.edible_duration)

    def _reward(self) -> EatResult:
        """Points plus the ghost-frightening effect."""
        return EatResult(points=self.points,
                         power_duration=self.power_duration)
