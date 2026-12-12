"""Basic model of a pacgum"""

from typing import ClassVar
from dataclasses import dataclass
from ..config import load_config


# Default config file is "config.json".
# If another file is passed as an argument, it must exists beforehand
CONFIG = load_config()


@dataclass
class Pacgum:
    """A small dot placed in a corridor.

    Attributes:
        points: Score awarded to the player after eating a pacgum
        eaten: A boolean used to state if a pacgum has been eaten or not
        pos: Position of the pacgum in the maze
    """
    points: ClassVar[int] = CONFIG.points_per_pacgum
    eaten: bool = False
    pos: tuple[int, int]

    def eat(self) -> int:
        """Mark the pacgum as eaten.

        Returns:
            The points earned, or 0 if it was already eaten.
        """
        if self.eaten:
            return 0
        self.eaten = True
        return self.points


@dataclass
class SuperPacgum(Pacgum):
    """A power pellet: worth more and makes ghosts edible for a while.
 
    Attributes:
        points: Score awarded when eaten (config: points_per_super_pacgum).
        edible_duration: Seconds during which ghosts are edible.
    """
    points: ClassVar[int] = CONFIG.points_per_super_pacgum
    eaten: bool = False
    pos: tuple[int, int]
